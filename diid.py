"""Oriented duplex model for the pinned MitoFragilityScore engine."""
from functools import lru_cache
import RNA

# Each standalone engine process imports this module before starting workers.
# Never switch global parameter sets while the duplex cache is live.
if not RNA.params_load_DNA_Mathews2004():
    raise RuntimeError("ViennaRNA could not load DNA Mathews 2004")
if RNA.param().param_file != "DNA - Mathews 2004" or RNA.md().temperature != 37.0:
    raise RuntimeError("Expected DNA Mathews 2004 at 37 C")


def oriented_windows(arm1, arm2, arm3, arm4):
    # All fragments arrive in increasing reference coordinates. The last three
    # are on the complementary strand and must be read in reverse order.
    a, b, c, d = arm2[::-1], arm3[::-1], arm1, arm4[::-1]
    return a, b, c, d, a + "NNN" + c, d + "NNN" + b


def contacts(structure, cut, left, right):
    """Count contacts on oriented strands W1-NNN-W3 & W4-NNN-W2."""
    stack = []
    ni = nd = 0
    for pos, symbol in enumerate(structure):
        if symbol == "(" and pos < cut:
            stack.append(pos)
        elif symbol == ")" and pos >= cut and stack:
            i, j = stack.pop(), pos - cut
            if i < left and j >= right + 3:
                ni += 1
            elif i >= left + 3 and j < right:
                nd += 1
            else:
                raise ValueError(f"Forbidden window contact at {i}, {j}")
        elif symbol != ".":
            raise ValueError("Invalid duplex or intramolecular pairing")
    if stack:
        raise ValueError("Unbalanced duplex")
    return ni, nd


@lru_cache(maxsize=16384)
def single(a, b):
    r = RNA.duplexfold(a, b)
    if r.energy >= RNA.INF / 100 or "(" not in r.structure:
        raise ValueError("No compatible single-channel duplex")
    return r.energy


def combined(a, b, c, d, x, y):
    if x != a + "NNN" + c or y != d + "NNN" + b:
        raise ValueError("Expected oriented W1-NNN-W3 and W4-NNN-W2")
    n = len(x)
    fc = RNA.fold_compound(x + "&" + y)
    # e permits intermolecular pairing or unpaired bases. x excludes spacers.
    mask = "e"*len(a) + "xxx" + "e"*(len(c)+len(d)) + "xxx" + "e"*len(b)
    if not fc.hc_add_from_db(mask, RNA.CONSTRAINT_DB_DEFAULT):
        raise ValueError("ViennaRNA rejected intermolecular constraints")
    # Prohibit W1-W4 and W3-W2, preserving other possible partners.
    for start, seq, offset, partner in ((1,a,n+1,d), (len(a)+4,c,n+len(d)+4,b)):
        for i in range(start, start+len(seq)):
            for j in range(offset, offset+len(partner)):
                fc.hc_add_bp(i, j, RNA.CONSTRAINT_CONTEXT_NONE | RNA.CONSTRAINT_CONTEXT_NO_REMOVE)
    structure, energy = fc.mfe()
    if len(structure) != n + len(y) or energy >= RNA.INF / 100:
        raise ValueError("No allowed combined duplex")
    ni, nd = contacts(structure, n, len(a), len(d))
    if not (ni or nd):
        raise ValueError("No intermolecular pairs")
    return round(energy, 2), ni, nd, structure[:n] + "&" + structure[n:]


def calculate_construct_energy(construct_id, window_sextuplet):
    a, b, c, d, x, y = window_sextuplet
    # The other block is unavailable, but keep the adjacent unpaired
    # spacer bases for terminal energy terms in the combined strands.
    ii = single(a + "NNN", "NNN" + b)
    dd = single("NNN" + c, d + "NNN")
    joint = combined(a,b,c,d,x,y)
    if joint[0] > min(ii,dd):
        raise ValueError(f"{construct_id}: combined optimum exceeds a feasible energy")
    return construct_id, (single(a,b), single(c,d), *joint, ii, dd)
