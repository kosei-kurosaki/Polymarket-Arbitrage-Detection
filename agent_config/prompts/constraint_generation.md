Given a relation type and two market prices, generate the probability constraint and check if it is violated.

subset: P(A) <= P(B)
mutex:  P(A) + P(B) <= 1.0
conditional: P(A) <= P(B)

Output JSON only:
{"constraint": "P(A) <= P(B)", "violated": true, "gap": 0.05}
