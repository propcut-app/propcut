"""Ed25519 signatures (RFC 8032) in plain Python, so nothing has to be installed to check a release signature.

The owner signs each release with a private key that never leaves the owner's computer. Every copy of PropCut holds only the
public key (in integrity.py) and uses it to check that the program files are exactly the ones the owner released.
Slow (about a tenth of a second per check) and not meant for anything else: use a vetted library for other work.
"""
import hashlib

q = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493


def _inv(x): return pow(x, q - 2, q)


D = -121665 * _inv(121666) % q
_I = pow(2, (q - 1) // 4, q)


def _xrecover(y):
    xx = (y * y - 1) * _inv(D * y * y + 1)
    x = pow(xx, (q + 3) // 8, q)
    if (x * x - xx) % q != 0: x = (x * _I) % q
    if (x * x - xx) % q != 0: raise ValueError("not on the curve")
    return q - x if x % 2 else x


_By = 4 * _inv(5); _Bx = _xrecover(_By); B = (_Bx % q, _By % q)


def _add(P, Q):
    x1, y1 = P; x2, y2 = Q; t = D * x1 * x2 * y1 * y2
    return ((x1 * y2 + x2 * y1) * _inv(1 + t) % q, (y1 * y2 + x1 * x2) * _inv(1 - t) % q)


def _mul(P, e):
    R = (0, 1)
    while e:
        if e & 1: R = _add(R, P)
        P = _add(P, P); e >>= 1
    return R


def _enc(P): x, y = P; return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _dec(s):
    if len(s) != 32: raise ValueError("bad length")
    v = int.from_bytes(s, "little"); y = v & ((1 << 255) - 1)
    if y >= q: raise ValueError("bad point")
    x = _xrecover(y)
    if (x & 1) != (v >> 255): x = (q - x) % q
    if (-x * x + y * y - 1 - D * x * x * y * y) % q != 0: raise ValueError("not on the curve")
    return (x, y)


def _h(m): return hashlib.sha512(m).digest()
def _hint(m): return int.from_bytes(_h(m), "little")


def _secret(sk):
    h = _h(sk); a = int.from_bytes(h[:32], "little"); a &= (1 << 254) - 8; a |= 1 << 254; return a, h[32:]


def public_key(sk):
    a, _ = _secret(sk); return _enc(_mul(B, a))


def sign(message, sk):
    a, prefix = _secret(sk); pk = _enc(_mul(B, a)); r = _hint(prefix + message) % L; R = _enc(_mul(B, r))
    return R + ((r + _hint(R + pk + message) * a) % L).to_bytes(32, "little")


def verify(signature, message, pk):
    """True only for a valid signature by the holder of the key that belongs to pk. Never raises."""
    try:
        if len(signature) != 64 or len(pk) != 32: return False
        R, A = _dec(signature[:32]), _dec(pk); S = int.from_bytes(signature[32:], "little")
        if S >= L: return False
        h = _hint(signature[:32] + pk + message)
        return _mul(B, S) == _add(R, _mul(A, h))
    except Exception:
        return False
