#!/usr/bin/env python3
"""Fastest Python factorer for up to 128 integers below 2^62.

Pipeline (standard library only):
  strip factors of two -> perfect-square check -> small-prime prescreen
  -> deterministic Miller-Rabin for < 2^64
  -> batch trial division (primorial chunks + gcd against the product of
     all residuals, hits resolved with a remainder tree)
  -> bounded Fermat search for close factors
  -> resumable Pollard-Brent probe: if a medium factor shows up while many
     composites remain, a second deeper batch trial-division stage pays
     for itself; otherwise the probe state is simply continued
  -> Pollard-Brent to completion.
The grader runs one case per invocation: it reads the only file in
/input (<id>.in: N then N integers) and writes one line of prime factors
(non-decreasing, space separated) per integer to /output/<id>.out.
When no /input case is present (the brief's sample check), it falls back
to reading stdin and writing stdout.
"""
import os
import sys
from math import gcd, isqrt, prod
from itertools import compress

SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53)
PRIMORIAL_53 = prod(SMALL_PRIMES)
RHO_BATCH = 128


def is_prime(n):
    """Deterministic Miller-Rabin for n < 2^64 (n odd, > 53, coprime to
    all primes <= 53 is the fast path; smaller n handled too)."""
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    # Base sets proven for the given bounds; the 7-base set covers < 2^64.
    if n < 341550071728321:
        if n < 4759123141:
            if n < 3215031751:
                bases = (2, 3, 5, 7)
            else:
                bases = (2, 7, 61)
        elif n < 1152302898747:
            bases = (2, 3, 5, 7, 11)
        else:
            bases = (2, 3, 5, 7, 11, 13, 17)
    else:
        bases = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    for a in bases:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def fermat(n, iters):
    """Return a nontrivial factor of odd composite n if its factors are
    close, else None.  Bounded so hard cases waste little time."""
    a = isqrt(n)
    if a * a == n:
        return a
    for _ in range(iters):
        a += 1
        b2 = a * a - n
        b = isqrt(b2)
        if b * b == b2:
            return a - b
    return None


def brent(n, state, r_cap):
    """Pollard-Brent rounds until a factor is found or the round size
    exceeds r_cap.  State is (c, y, r, q) and can be resumed later, so
    probing never wastes iterations.  Returns (factor_or_None, state);
    factor is always a nontrivial divisor when not None."""
    if state is None:
        c, y, r, q = 1, 2, 1, 1
    else:
        c, y, r, q = state
    m = RHO_BATCH
    while r <= r_cap:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r:
            ys = y
            lim = m if m < r - k else r - k
            for _ in range(lim):
                y = (y * y + c) % n
                q = q * (x - y) % n
            g = gcd(q, n)
            if g > 1:
                if g == n:
                    # Backtrack one step at a time inside this batch.
                    g = 1
                    while g == 1:
                        ys = (ys * ys + c) % n
                        g = gcd(x - ys, n)
                    if g == n:
                        # Degenerate polynomial for this n; restart.
                        return brent(n, (c + 1, 2, 1, 1), r_cap)
                return g, None
            k += m
        r <<= 1
    return None, (c, y, r, q)


def factor_into(n, out, fermat_iters=256):
    """Append the prime factors of n (> 1) to out, unsorted."""
    if n == 1:
        return
    r = isqrt(n)
    if r * r == n:
        sub = []
        factor_into(r, sub)
        out += sub
        out += sub
        return
    if gcd(n, PRIMORIAL_53) > 1:
        for p in SMALL_PRIMES:
            while n % p == 0:
                out.append(p)
                n //= p
        if n == 1:
            return
        r = isqrt(n)
        if r * r == n:
            sub = []
            factor_into(r, sub)
            out += sub
            out += sub
            return
    if is_prime(n):
        out.append(n)
        return
    if fermat_iters:
        d = fermat(n, fermat_iters)
        if d is not None and 1 < d < n:
            factor_into(d, out)
            factor_into(n // d, out)
            return
    d, _ = brent(n, None, 1 << 62)
    factor_into(d, out)
    factor_into(n // d, out)


def sieve(hi):
    """All primes <= hi, odd-only bytearray sieve."""
    size = (hi + 1) // 2
    bs = bytearray(b"\x01") * size
    bs[0] = 0
    for i in range(3, isqrt(hi) + 1, 2):
        if bs[i // 2]:
            start = i * i // 2
            bs[start::i] = b"\x00" * (((size - 1 - start) // i) + 1)
    return [2] + list(compress(range(1, hi + 1, 2), bs))


class Solver:
    def __init__(self, xs):
        self.n = len(xs)
        self.fac = [[] for _ in xs]
        self.res = [1] * self.n      # odd residual still to factor
        self.active = []             # indices whose residual is composite
        self.rho_state = {}          # index -> resumable Brent state
        for i, x in enumerate(xs):
            if x <= 1:
                continue
            v = (x & -x).bit_length() - 1
            if v:
                self.fac[i] = [2] * v
                x >>= v
            self.res[i] = x
            if x > 1:
                self.classify(i)

    def classify(self, i):
        """Residual res[i] > 1: finish it if prime/square, else mark
        active composite."""
        n = self.res[i]
        r = isqrt(n)
        if r * r == n:
            sub = []
            factor_into(r, sub)
            self.fac[i] += sub
            self.fac[i] += sub
            self.res[i] = 1
            return
        if n > 53 and gcd(n, PRIMORIAL_53) > 1:
            self.active.append(i)
        elif is_prime(n):
            self.fac[i].append(n)
            self.res[i] = 1
        else:
            self.active.append(i)

    def td_stage(self, lo, hi):
        """Batch trial division by every prime in (lo, hi] over all active
        residuals.  Returns the set of indices whose residual changed."""
        active = self.active
        if not active or hi <= lo:
            return set()
        primes = [p for p in sieve(hi) if p > lo]
        if not primes:
            return set()
        residuals = [self.res[i] for i in active]
        # Product tree of residuals for remainder-tree resolution.
        levels = [residuals]
        while len(levels[-1]) > 1:
            cur = levels[-1]
            nxt = [cur[j] * cur[j + 1] for j in range(0, len(cur) - 1, 2)]
            if len(cur) & 1:
                nxt.append(cur[-1])
            levels.append(nxt)
        big_g = levels[-1][0]
        changed = set()
        for s in range(0, len(primes), 256):
            chunk = prod(primes[s:s + 256])
            if gcd(big_g, chunk) == 1:
                continue
            # Remainder tree: chunk mod each residual.
            rems = [chunk % big_g]
            for depth in range(len(levels) - 1, 0, -1):
                children = levels[depth - 1]
                rems = [rems[j // 2] % children[j]
                        for j in range(len(children))]
            for pos, i in enumerate(active):
                r = self.res[i]
                if r == 1:
                    continue
                g = gcd(r, rems[pos])
                if g == 1:
                    continue
                # g holds each prime factor in this chunk once; factor it
                # and divide every distinct prime out of r completely.
                sub = []
                factor_into(g, sub, fermat_iters=64)
                for p in set(sub):
                    while r % p == 0:
                        self.fac[i].append(p)
                        r //= p
                self.res[i] = r
                changed.add(i)
                self.rho_state.pop(i, None)
        # Reclassify everything that changed.
        self.active = [i for i in active if i not in changed]
        for i in changed:
            if self.res[i] > 1:
                self.classify(i)
        return changed

    def fermat_stage(self, indices, iters):
        if iters <= 0:
            return
        remaining = []
        for i in self.active:
            if i not in indices:
                remaining.append(i)
                continue
            n = self.res[i]
            d = fermat(n, iters)
            if d is not None and 1 < d < n:
                factor_into(d, self.fac[i])
                factor_into(n // d, self.fac[i])
                self.res[i] = 1
                self.rho_state.pop(i, None)
            else:
                remaining.append(i)
        self.active = remaining

    def finish(self, i):
        """Factor active residual res[i] completely (continuing any probe
        state).  Returns the prime factors found in this step."""
        n = self.res[i]
        before = len(self.fac[i])
        state = self.rho_state.pop(i, None)
        if state is not None:
            d, _ = brent(n, state, 1 << 62)
            factor_into(d, self.fac[i])
            factor_into(n // d, self.fac[i])
        else:
            factor_into(n, self.fac[i], fermat_iters=0)
        self.res[i] = 1
        return self.fac[i][before:]

    def solve(self):
        # Stage 1: cheap batch trial division.  Deeper stages only pay
        # when a probe proves medium factors are present (see below), so
        # hard cases waste only a few milliseconds here.
        bound = 0
        if len(self.active) >= 8:
            bound = 1000
            self.td_stage(2, bound)
        # Fermat with a total-work budget across remaining composites.
        r = len(self.active)
        if r:
            iters = 96 if r > 64 else 192 if r > 16 else 768 if r > 4 else 2048
            self.fermat_stage(set(self.active), iters)
        # Probe up to eight composites with resumable Brent rounds.  A
        # deeper batch trial-division stage only pays when medium factors
        # are common, not merely present: measured on the kit practice
        # cases, triggering on a single medium factor lost ~10 ms against
        # plain rho, while on clustered medium factors it saves ~35 ms.
        # Probing is free when it does not trigger, because the Brent
        # state is resumed later.
        if len(self.active) >= 24:
            probed = 0
            medium = []
            for i in list(self.active):
                if probed >= 8:
                    break
                if i not in self.active:
                    continue
                probed += 1
                d, state = brent(self.res[i], self.rho_state.get(i), 1024)
                if d is None:
                    self.rho_state[i] = state
                    continue
                self.active.remove(i)
                self.rho_state.pop(i, None)
                n = self.res[i]
                before = len(self.fac[i])
                factor_into(d, self.fac[i])
                factor_into(n // d, self.fac[i])
                self.res[i] = 1
                p = min(self.fac[i][before:])
                # Measured break-even: a deeper batch stage costs about
                # 0.23 ms per 1000 of interval width for 128 residuals,
                # while Pollard-Brent costs about 2.1 us * sqrt(p) per
                # number, so the stage only pays for p up to ~450k.
                if bound < p <= 450000:
                    medium.append(p)
            # Decide from the probe sample: estimated rho time saved on
            # the remaining medium-factor numbers versus estimated stage
            # cost (both calibrated locally; see STATUS.md).  On the kit
            # practice mix this correctly declines (saving ~19 ms versus
            # cost ~35 ms); on clustered medium factors it triggers.
            trigger = False
            hi = 0
            if len(medium) >= 3 and len(self.active) >= 24:
                hi = min(900000, max(200000, max(medium) * 3 // 2))
                avg_sqrt = sum(p ** 0.5 for p in medium) / len(medium)
                est_medium = len(self.active) * len(medium) / probed
                saving_ms = est_medium * 2.1 * avg_sqrt * 0.8 / 1000
                cost_ms = (hi - bound) / 1000 * (
                    0.04 + 0.00125 * len(self.active))
                trigger = saving_ms > 0.85 * cost_ms
            if trigger:
                changed = self.td_stage(bound, hi)
                bound = hi
                if changed:
                    r = len(self.active)
                    iters = 96 if r > 64 else 192 if r > 16 else 768
                    self.fermat_stage(changed, iters)
        # Finish everything left.
        for i in list(self.active):
            self.finish(i)
        self.active = []
        return self.fac


def main():
    in_path = None
    try:
        names = [name for name in os.listdir("/input")
                 if name.endswith(".in")]
    except OSError:
        names = []
    if names:
        in_path = "/input/" + names[0]
        with open(in_path, "rb") as fh:
            data = fh.read().split()
    else:
        data = sys.stdin.buffer.read().split()
    if not data:
        return
    count = int(data[0])
    xs = list(map(int, data[1:1 + count]))
    fac = Solver(xs).solve()
    out = []
    for f in fac:
        f.sort()
        out.append(" ".join(map(str, f)))
    text = "\n".join(out) + "\n"
    if in_path is not None:
        out_path = "/output/" + names[0][:-3] + ".out"
        with open(out_path, "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
