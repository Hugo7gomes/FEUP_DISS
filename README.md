# FEUP_DISS
### Approach 1
Neural network using teams, matchday, and recent form.
### Approach 2
Statistical model using the same data plus LLM-extracted news features.


### Results
![alt text](results.png)



falar prof: Uma neural network com features adicionais extraídas pelo LLM teria maior probabilidade de fazer overfit. A logistic regression é mais estável, interpretável e adequada para um dataset tão pequeno.
Com vários milhares de jogos históricos, uma neural network tornar-se-ia uma escolha mais razoável.

NEWS -> LLM -> RES + STATS -> MOD -> RES ✔️

LLM -> STATS -> RES 

STATS -> MOD -> RES

STATS -> LLM -> FEATS -> MOD -> RES

STATS -> LLM -> FEATS + STATS -> MOD -> RES

STATS -> LLM -> RES

STATS + NEWS-> LLM -> RES

STATS + NEWS -> LLM -> FEATS + STATS -> MOD -> RES