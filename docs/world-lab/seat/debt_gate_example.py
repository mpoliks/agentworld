"""Arithmetic witnesses for dbce6ba. No runner imports or data."""
from fractions import Fraction
from math import comb

observed = sum(10 / 10 - 8 / 10 for _ in range(6)) / 6
exact = Fraction(10 - 8, 10)
tail = Fraction(comb(18, 10), comb(20, 10)) ** 6
assert observed < 0.2 and exact == Fraction(1, 5) and tail < Fraction(1, 40)
print(observed, exact, float(tail))
