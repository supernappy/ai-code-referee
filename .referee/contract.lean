-- Independent synthetic quote contract, not real business policy.
import Lean
structure Row where
  d : Nat
  floor : Nat
  located : Bool
  status : Nat
  hasAmounts : Bool
  noAmounts : Bool
  low : Nat
  high : Nat
  fee : Nat
  deriving DecidableEq
def baseLow (d : Nat) : Nat :=
  if d ≤ 50 then 1000 else if d ≤ 100 then 1500 else 1500 + 5 * (d - 100)
def baseHigh (d : Nat) : Nat :=
  if d ≤ 50 then 1500 else if d ≤ 100 then 2000 else 2000 + 10 * (d - 100)
def valid (r : Row) : Bool :=
  if !r.located then r.status == 0 && r.noAmounts
  else if r.d > 200 then r.status == 2 && r.noAmounts
  else
    let low := max (baseLow r.d) r.floor
    let high := max (baseHigh r.d) low
    r.status == 1 && r.hasAmounts && r.low == low && r.high == high && r.fee == low
set_option maxRecDepth 10000
set_option maxHeartbeats 4000000
