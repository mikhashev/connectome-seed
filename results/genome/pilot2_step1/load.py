"""Connection data -> summed counts, with the Tier-2 seal enforced here (plan sections 4, 5, 7.4).

Clarification of the plan: sealed data is dropped while aggregating, twice over:
  * a neuron pair whose own two hemilineage labels form a sealed unit (this covers types outside
    the scored grid and minority neurons of a scored type, and the lineage companion);
  * a whole type cell whose unit (by the two type labels) is sealed.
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

    def __init__(self, grid, neurons, pre, post, weight):
        self.grid = grid
        self.neurons = neurons
        self.pre, self.post, self.weight = pre, post, weight   # neuron indices, summed per pair
        index = {t: i for i, t in enumerate(grid.types)}
        self.type_of = np.array([index.get(t, -1) for t in neurons["type"]], dtype=np.int64)
        self.lin_of = _lineage_index(grid, neurons)

    def types(self, side=None):
        """Type x type summed synapse counts; side "L"/"R" keeps presynaptic neurons of that side."""
        n = self.grid.n
        a, b = self.type_of[self.pre], self.type_of[self.post]
        keep = (a >= 0) & (b >= 0)
        if side is not None:
            keep &= self.neurons["side"][self.pre] == side
        flat = a[keep] * n + b[keep]
        total = np.bincount(flat, weights=self.weight[keep], minlength=n * n)
        sealed = np.isin(self.grid.cell_fold, SEALED_FOLDS)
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


def aggregate(grid, neurons, batches):
    """`batches` yields (pre_id, post_id, weight) arrays; rows may repeat a pair (per neuropil)."""
    ids = neurons["id"]
    order = np.argsort(ids)
    sorted_ids = ids[order]
    lin = _lineage_index(grid, neurons)
    sealed_unit = np.isin(grid.unit_fold, SEALED_FOLDS)
    n = len(ids)

    def index_of(x):
        pos = np.minimum(np.searchsorted(sorted_ids, x), n - 1)
        return np.where(sorted_ids[pos] == x, order[pos], -1)

    keys, weights = [], []
    for pre, post, w in batches:
        i, j = index_of(pre), index_of(post)
        keep = (i >= 0) & (j >= 0)
        i, j, w = i[keep], j[keep], np.asarray(w)[keep]
        a, b = lin[i], lin[j]
        both = (a >= 0) & (b >= 0)
        drop = np.zeros(len(i), dtype=bool)
        drop[both] = sealed_unit[a[both], b[both]]
        keys.append(i[~drop] * n + j[~drop])
        weights.append(w[~drop].astype(np.int64))
    key = np.concatenate(keys) if keys else np.zeros(0, np.int64)
    w = np.concatenate(weights) if weights else np.zeros(0, np.int64)
    unique, inverse = np.unique(key, return_inverse=True)
    total = np.bincount(inverse, weights=w, minlength=len(unique)).astype(np.int64)
    return Connections(grid, neurons, unique // n, unique % n, total)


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
