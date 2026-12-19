# WAF Tuning Note

- False-positive candidate: `GET /records?q=O'Brien`
- Narrow exclusion scope: `SecRuleUpdateTargetById 942100 !ARGS:q` scoped to `/records` only; do not disable CRS rules globally.
