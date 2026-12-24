"""Connection data -> summed counts, with the Tier-2 seal enforced here (plan sections 4, 5, 7.4).

Clarification of the plan: sealed data is dropped while aggregating, twice over:
  * a neuron pair for which any lineage the two neurons may belong to forms a sealed unit (see
    `possible_lineages`; this covers types outside the scored grid, minority neurons of a scored
    type, male labels spelled differently from FlyWire's, and the lineage companion);
  * a whole type cell whose unit (by the two type labels) is sealed.
A cell with an unscored type that lost any neuron pair this way is marked sealed as a whole, so
that N1 never trains on a zero that only means "not read". Known from annotations alone.
What remains is held in `Sealed` tables. Their two accessors (`dense`, `cells`) are the only way to
read values, and both raise SealError on a request that touches a sealed cell. Every arm uses them.
"""
import numpy as np

from grid import SEALED_FOLDS

WEIGHT_FILES = {
    "flywire": ("FlyWire/proofread_connections_783.feather",
                ("pre_pt_root_id", "post_pt_root_id", "syn_count")),
    "male": ("Janelia/connectome-weights-male-cns-v1.0-minconf-0.5.feather",
             ("body_pre", "body_post", "weight")),
}


class SealError(RuntimeError):
    pass


class Sealed:
    """A square table of counts whose sealed cells cannot be read."""

    def __init__(self, values, sealed):
        sealed = np.asarray(sealed, dtype=bool)
        values = np.asarray(values)
        if values.shape != sealed.shape:
            raise ValueError("values and sealed mask differ in shape")
        self._values = np.where(sealed, 0, values).astype(values.dtype)
        self.sealed = sealed

    def _check(self, mask):
        if mask.dtype != bool or mask.shape != self.sealed.shape:
            raise ValueError("a boolean mask of the table's shape is required")
        hits = int(np.count_nonzero(mask & self.sealed))
        if hits:
            raise SealError(f"REFUSED (ADR-006): request covers {hits} sealed cells")

    def dense(self, mask):
        """Table with the requested cells and zeros elsewhere."""
        self._check(mask)
        return np.where(mask, self._values, 0).astype(self._values.dtype)

    def cells(self, mask):
        """Requested cells, in row-major order."""
        self._check(mask)
        return self._values[mask]


class Connections:
    """Unsealed central-brain neuron pairs of one animal."""

    def __init__(self, grid, neurons, pre, post, weight, partial=None):
        self.grid = grid
        self.neurons = neurons
        self.pre, self.post, self.weight = pre, post, weight   # neuron indices, summed per pair
        index = {t: i for i, t in enumerate(grid.types)}
        self.type_of = np.array([index.get(t, -1) for t in neurons["type"]], dtype=np.int64)
        self.lin_of = _lineage_index(grid, neurons)
        self.partial = np.zeros((grid.n, grid.n), bool) if partial is None else partial

    def types(self, side=None):
        """Type x type summed synapse counts; side "L"/"R" keeps presynaptic neurons of that side."""
        n = self.grid.n
        a, b = self.type_of[self.pre], self.type_of[self.post]
        keep = (a >= 0) & (b >= 0)
        if side is not None:
            keep &= self.neurons["side"][self.pre] == side
        flat = a[keep] * n + b[keep]
        total = np.bincount(flat, weights=self.weight[keep], minlength=n * n)
        cell_fold = self.grid.cell_fold
        sealed = np.isin(cell_fold, SEALED_FOLDS) | (self.partial & (cell_fold < 0))
        return Sealed(total.astype(np.int32).reshape(n, n), sealed)

    def lineage(self, threshold):
        """Hemilineage x hemilineage: (neuron pairs with weight >= threshold, synapses, neurons)."""
        L = len(self.grid.lineages)
        a, b = self.lin_of[self.pre], self.lin_of[self.post]
        keep = (a >= 0) & (b >= 0)
        flat = a[keep] * L + b[keep]
        w = self.weight[keep]
        edges = np.bincount(flat[w >= threshold], minlength=L * L).reshape(L, L)
        synapses = np.bincount(flat, weights=w, minlength=L * L).astype(np.int64).reshape(L, L)
        sealed = np.isin(self.grid.unit_fold, SEALED_FOLDS)
        sizes = np.bincount(self.lin_of[self.lin_of >= 0], minlength=L)
        return Sealed(edges, sealed), Sealed(synapses, sealed), sizes


def _lineage_index(grid, neurons):
    index = {name: i for i, name in enumerate(grid.lineages)}
    return np.array([index.get(x, -1) for x in neurons["lineage"]], dtype=np.int64)


def possible_lineages(grid, neurons):
    """neurons x grid lineages, bool: the hemilineages a neuron may belong to, for the seal.

    Units are named by FlyWire labels, and the male table spells some of them more coarsely (LB0
    for LB0_anterior, LB3 for LB3__prim). So a neuron counts under its own label, under the lineage
    of its type if that is scored, and otherwise under every grid lineage that is absent from this
    animal's labels and extends the neuron's label by "_..."; a label finer than a grid lineage
    counts under that lineage. Doubt drops the pair.
    """
    own = _lineage_index(grid, neurons)
    out = np.zeros((len(own), len(grid.lineages)), dtype=bool)
    out[own >= 0, own[own >= 0]] = True
    type_lin = dict(zip(grid.types, grid.type_lin))
    by_type = np.array([type_lin.get(t, -1) for t in neurons["type"]], dtype=np.int64)
    out[by_type >= 0, by_type[by_type >= 0]] = True
    labels = set(neurons["lineage"]) - {""}
    for k, name in enumerate(grid.lineages):
        if name not in labels:
            coarse = {x for x in labels if name.startswith(x + "_")}
            out[(by_type < 0) & np.isin(neurons["lineage"], list(coarse)), k] = True
        fine = {x for x in labels - set(grid.lineages) if x.startswith(name + "_")}
        out[np.isin(neurons["lineage"], list(fine)), k] = True
    return out


def aggregate(grid, neurons, batches):
    """`batches` yields (pre_id, post_id, weight) arrays; rows may repeat a pair (per neuropil)."""
    ids = neurons["id"]
    order = np.argsort(ids)
    sorted_ids = ids[order]
    n = len(ids)
    # Neurons with the same set of possible lineages share a class; a pair of classes is sealed
    # if any combination of their lineages is.
    sets, kind = np.unique(possible_lineages(grid, neurons), axis=0, return_inverse=True)
    kind = kind.ravel()
    sets = sets.astype(np.int64)
    sealed_kinds = sets @ np.isin(grid.unit_fold, SEALED_FOLDS).astype(np.int64) @ sets.T > 0

    def index_of(x):
        pos = np.minimum(np.searchsorted(sorted_ids, x), n - 1)
        return np.where(sorted_ids[pos] == x, order[pos], -1)

    index = {t: i for i, t in enumerate(grid.types)}
    type_of = np.array([index.get(t, -1) for t in neurons["type"]], dtype=np.int64)
    has = np.zeros((grid.n, len(sets)))                       # type x class: has such a neuron
    has[type_of[type_of >= 0], kind[type_of >= 0]] = 1
    partial = has @ sealed_kinds.astype(float) @ has.T > 0

    keys, weights = [], []
    for pre, post, w in batches:
        i, j = index_of(pre), index_of(post)
        keep = (i >= 0) & (j >= 0)
        i, j, w = i[keep], j[keep], np.asarray(w)[keep]
        drop = sealed_kinds[kind[i], kind[j]]
        keys.append(i[~drop] * n + j[~drop])
        weights.append(w[~drop].astype(np.int64))
    key = np.concatenate(keys) if keys else np.zeros(0, np.int64)
    w = np.concatenate(weights) if weights else np.zeros(0, np.int64)
    unique, inverse = np.unique(key, return_inverse=True)
    total = np.bincount(inverse, weights=w, minlength=len(unique)).astype(np.int64)
    return Connections(grid, neurons, unique // n, unique % n, total, partial)


def read_batches(path, columns):
    """Stream the three needed columns of a connection feather file (needs pyarrow)."""
    import pyarrow as pa
    import pyarrow.ipc as ipc
    with pa.memory_map(str(path)) as source:
        reader = ipc.open_file(source)
        for k in range(reader.num_record_batches):
            batch = reader.get_batch(k)
            yield tuple(batch.column(c).to_numpy(zero_copy_only=False) for c in columns)


def male_threshold(flywire_table, male_table, cells, flywire_threshold=5):
    """Integer male threshold whose density on `cells` is closest to FlyWire's; ties: the larger."""
    target = int(np.count_nonzero(flywire_table.cells(cells) >= flywire_threshold))
    values = male_table.cells(cells)
    top = int(values.max(initial=0)) + 1
    at_least = np.cumsum(np.bincount(values, minlength=top + 1)[::-1])[::-1]  # count(>= t)
    gap = np.abs(at_least[1:top + 1] - target)          # same number of cells in both animals
    return int(top - np.argmin(gap[::-1]))
