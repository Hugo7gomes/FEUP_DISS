#!/usr/bin/env python3
import json
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "liga_portugal_2025_26.sqlite"
JSON_PATH = BASE_DIR / "games2026.json"


def load_raw_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def to_int(value, default=None):
    if value is None:
        return default
    try:
        if isinstance(value, str):
            value = value.strip()
            if value == "":
                return default
        return int(value)
    except (TypeError, ValueError):
        return default


# --------- Schema creation ---------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Basic edition info
    cur.execute("""
        CREATE TABLE IF NOT EXISTS edition (
            id INTEGER PRIMARY KEY,
            name_edition TEXT,
            color_edition TEXT,
            jornada_actual INTEGER,
            img TEXT,
            fk_competicao INTEGER
        )
    """)

    # Standings table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS standings (
            stage_id INTEGER,
            position INTEGER,
            teamid INTEGER,
            team TEXT,
            points INTEGER,
            wins INTEGER,
            draws INTEGER,
            defeats INTEGER,
            goals_for INTEGER,
            goals_against INTEGER
        )
    """)

    # Matches table (common useful subset of fields)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY,
            stage_id INTEGER,
            day INTEGER,
            id_home_team INTEGER,
            id_away_team INTEGER,
            name_home_team TEXT,
            name_away_team TEXT,
            home_goals INTEGER,
            away_goals INTEGER,
            date_match TEXT,
            finaltime INTEGER
        )
    """)

    # Goalscorers table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS goalscorers (
            match_id INTEGER,
            fk_jogador INTEGER,
            abrev TEXT,
            fk_equipa INTEGER,
            fk_pais INTEGER,
            minute INTEGER,
            minute_extra INTEGER,
            golo_pb INTEGER,
            golo_gp INTEGER
        )
    """)

    # Top scorers table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS top_scores (
            rank INTEGER,
            fk_pais INTEGER,
            descr_jogador TEXT,
            valor INTEGER,
            golosgp INTEGER,
            descr_equipas TEXT,
            player_flag TEXT
        )
    """)

    # Top scorers – teams per player (many-to-one)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS top_scores_teams (
            rank INTEGER,
            fk_jogador INTEGER,
            fk_equipa INTEGER,
            fk_pais_equipa INTEGER,
            descr_equipa TEXT,
            id_equipa_na_epoca INTEGER,
            abrev_equipa_na_epoca TEXT
        )
    """)

    conn.commit()


# --------- Helpers for flattened keys ---------

stage_re = re.compile(r"^data\.stages\[(\d+)\]\.")
standing_re = re.compile(r"^data\.stages\[(\d+)\]\.standings\[(\d+)\]\.(.+)$")
match_re = re.compile(r"^data\.stages\[(\d+)\]\.matches\[(\d+)\]\.(.+)$")
top_score_re = re.compile(r"^data\.top_scores\[(\d+)\]\.(.+)$")


def flatten_json(obj, prefix=""):
    """
    Turn a nested dict/list JSON into a flat dict of dotted keys.
    Example:
        {"a": {"b": 1}, "c": [ {"d": 2} ] }
    -> {
        "a.b": 1,
        "c[0].d": 2
    }
    """
    flat = {}

    if isinstance(obj, dict):
        for k, v in obj.items():
            new_prefix = f"{prefix}.{k}" if prefix else k
            flat.update(flatten_json(v, new_prefix))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            new_prefix = f"{prefix}[{i}]"
            flat.update(flatten_json(v, new_prefix))
    else:
        flat[prefix] = obj

    return flat


# --------- Extraction functions ---------

def insert_edition(conn, flat):
    cur = conn.cursor()

    edition = {
        "id": flat.get("data.edition.id"),
        "name_edition": flat.get("data.edition.name_edition"),
        "color_edition": flat.get("data.edition.color_edition"),
        "jornada_actual": flat.get("data.edition.jornada_actual"),
        "img": flat.get("data.edition.img"),
        "fk_competicao": flat.get("data.edition.fk_competicao"),
    }

    cur.execute("""
        INSERT OR REPLACE INTO edition
        (id, name_edition, color_edition, jornada_actual, img, fk_competicao)
        VALUES (:id, :name_edition, :color_edition, :jornada_actual, :img, :fk_competicao)
    """, edition)

    conn.commit()


def extract_standings(conn, flat):
    cur = conn.cursor()

    # Group all standings entries by (stage_id, index)
    standings_tmp = {}

    for key, value in flat.items():
        m = standing_re.match(key)
        if not m:
            continue
        stage_idx, pos_idx, field = m.groups()
        stage_idx = int(stage_idx)
        pos_idx = int(pos_idx)

        # Stage id itself is at data.stages[stage_idx].id
        stage_id_key = f"data.stages[{stage_idx}].id"
        stage_id = flat.get(stage_id_key)

        standings_tmp.setdefault((stage_id, pos_idx), {})[field] = value

    for (stage_id, _pos_idx), row in standings_tmp.items():
        row_out = {
            "stage_id": stage_id,
            "position": to_int(row.get("position"), 0),
            "teamid": to_int(row.get("teamid"), 0),
            "team": row.get("team"),
            "points": to_int(row.get("points"), 0),
            "wins": to_int(row.get("wins"), 0),
            "draws": to_int(row.get("draws"), 0),
            "defeats": to_int(row.get("defeats"), 0),
            "goals_for": to_int(row.get("goals_for"), 0),
            "goals_against": to_int(row.get("goals_against"), 0),
        }
        cur.execute("""
            INSERT INTO standings
            (stage_id, position, teamid, team, points, wins, draws, defeats, goals_for, goals_against)
            VALUES (:stage_id, :position, :teamid, :team, :points, :wins, :draws, :defeats, :goals_for, :goals_against)
        """, row_out)

    conn.commit()


def extract_matches_and_goals(conn, flat):
    cur = conn.cursor()

    # Temporarily store goalscorers JSON arrays by (stage_idx, match_idx)
    goals_json_by_matchkey = {}

    # Insert matches
    for key, value in flat.items():
        m = match_re.match(key)
        if not m:
            continue
        stage_idx, match_idx, field = m.groups()
        stage_idx = int(stage_idx)
        match_idx = int(match_idx)

        # We only handle scalar fields here; goalscorers we'll pull from the raw JSON, not flat dict
        if field == "goalscorers":
            goals_json_by_matchkey[(stage_idx, match_idx)] = value
            continue

    # Now actually build match rows by reading raw nested structure
    # This is simpler using the original (non-flattened) JSON.
    # We'll re-load it and walk data.stages[*].matches[*]

    # Re-load raw JSON (since in this function we only have the flat dict)
    # Better: accept the original object as parameter instead – refactor a bit:
    # For simplicity here, we'll assume raw is stored globally after first load.
    raise_not_used = False


def extract_matches_and_goals_from_raw(conn, raw):
    cur = conn.cursor()

    stages = raw.get("data", {}).get("stages", [])
    for stage in stages:
        stage_id = stage.get("id")
        matches = stage.get("matches", [])
        for m in matches:
            match_id = to_int(m.get("ID"))
            if match_id is None:
                continue

            match_row = {
                "id": match_id,
                "stage_id": stage_id,
                "day": to_int(m.get("day")),
                "id_home_team": to_int(m.get("id_home_team"), 0),
                "id_away_team": to_int(m.get("id_away_team"), 0),
                "name_home_team": m.get("name_home_team"),
                "name_away_team": m.get("name_away_team"),
                "home_goals": to_int(m.get("home_goals"), 0),
                "away_goals": to_int(m.get("away_goals"), 0),
                "date_match": m.get("date_match"),
                "finaltime": to_int(m.get("finaltime")),
            }

            cur.execute("""
                INSERT OR REPLACE INTO matches
                (id, stage_id, day, id_home_team, id_away_team,
                 name_home_team, name_away_team, home_goals, away_goals,
                 date_match, finaltime)
                VALUES (:id, :stage_id, :day, :id_home_team, :id_away_team,
                        :name_home_team, :name_away_team, :home_goals, :away_goals,
                        :date_match, :finaltime)
            """, match_row)

            # Goalscorers
            goalscorers = m.get("goalscorers", [])
            if not isinstance(goalscorers, list):
                goalscorers = []

            for g in goalscorers:
                if not isinstance(g, dict):
                    continue

                g_row = {
                    "match_id": match_row["id"],
                    "fk_jogador": to_int(g.get("fk_jogador"), 0),
                    "abrev": g.get("abrev"),
                    "fk_equipa": to_int(g.get("fk_equipa"), 0),
                    "fk_pais": to_int(g.get("fk_pais"), 0),
                    "minute": to_int(g.get("minute"), 0),
                    "minute_extra": to_int(g.get("minute_extra"), 0),
                    "golo_pb": to_int(g.get("golo_pb"), 0),
                    "golo_gp": to_int(g.get("golo_gp"), 0),
                }
                cur.execute("""
                    INSERT INTO goalscorers
                    (match_id, fk_jogador, abrev, fk_equipa, fk_pais,
                     minute, minute_extra, golo_pb, golo_gp)
                    VALUES (:match_id, :fk_jogador, :abrev, :fk_equipa, :fk_pais,
                            :minute, :minute_extra, :golo_pb, :golo_gp)
                """, g_row)

    conn.commit()


def extract_top_scores(conn, raw):
    cur = conn.cursor()

    top_scores = raw.get("data", {}).get("top_scores", [])
    if not isinstance(top_scores, list):
        top_scores = []

    for i, ts in enumerate(top_scores):
        if not isinstance(ts, dict):
            continue
        rank = i + 1
        row = {
            "rank": rank,
            "fk_pais": to_int(ts.get("fk_pais"), 0),
            "descr_jogador": ts.get("descr_jogador"),
            "valor": to_int(ts.get("valor"), 0),
            "golosgp": to_int(ts.get("golosgp"), 0),
            "descr_equipas": ts.get("descr_equipas"),
            "player_flag": ts.get("player_flag"),
        }
        cur.execute("""
            INSERT INTO top_scores
            (rank, fk_pais, descr_jogador, valor, golosgp, descr_equipas, player_flag)
            VALUES (:rank, :fk_pais, :descr_jogador, :valor, :golosgp, :descr_equipas, :player_flag)
        """, row)

        equipas = ts.get("equipas", [])
        if not isinstance(equipas, list):
            equipas = []

        for team in equipas:
            if not isinstance(team, dict):
                continue

            team_row = {
                "rank": rank,
                "fk_jogador": to_int(team.get("fk_jogador"), 0),
                "fk_equipa": to_int(team.get("fk_equipa"), 0),
                "fk_pais_equipa": to_int(team.get("fk_pais_equipa"), 0),
                "descr_equipa": team.get("descr_equipa"),
                "id_equipa_na_epoca": to_int(team.get("id_equipa_na_epoca"), 0),
                "abrev_equipa_na_epoca": team.get("abrev_equipa_na_epoca"),
            }
            cur.execute("""
                INSERT INTO top_scores_teams
                (rank, fk_jogador, fk_equipa, fk_pais_equipa,
                 descr_equipa, id_equipa_na_epoca, abrev_equipa_na_epoca)
                VALUES (:rank, :fk_jogador, :fk_equipa, :fk_pais_equipa,
                        :descr_equipa, :id_equipa_na_epoca, :abrev_equipa_na_epoca)
            """, team_row)

    conn.commit()


def main():
    # 1. Load raw JSON (must be valid JSON)
    raw = load_raw_json(JSON_PATH)

    # 2. Flatten for edition + standings (matches handled from raw)
    flat = flatten_json(raw)

    # 3. Create DB and tables
    conn = sqlite3.connect(DB_PATH)
    create_tables(conn)

    # 4. Insert edition
    insert_edition(conn, flat)

    # 5. Standings
    extract_standings(conn, flat)

    # 6. Matches + goals
    extract_matches_and_goals_from_raw(conn, raw)

    # 7. Top scorers
    extract_top_scores(conn, raw)

    conn.close()
    print(f"SQLite database created at: {DB_PATH}")


if __name__ == "__main__":
    main()
