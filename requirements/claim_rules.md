# Story: Claim adjudication API (synthetic data only)
POST /claims with JSON: member_active (bool),
amount (number), prior_auth (bool)

- R1: If member_active is not true, status is DENIED.
- R2: If amount is missing, not a number, or <= 0,
  return HTTP 400.
- R3: If amount > 1000 and prior_auth is not true,
  status is PENDED.
- R4: Otherwise status is APPROVED.
  Exactly 1000 needs no prior auth.
- R5: If amount > 100000, status is DENIED.

Rules apply in this order: R2, R1, R5, R3, R4.
