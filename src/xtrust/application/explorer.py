"""Read-only full snapshot queries; only a bounded page crosses the UI bridge."""
from collections import Counter
import math
import csv
import io

class Explorer:
    def __init__(self, records, types):
        self.records = records
        self.types = types
        self.counts = Counter(records)
        self._cache_key = None
        self._cache_rows = []

    def select(self, query='', quality=0, column=-1, ascending=True, field=-1, term='', secondary=-1, secondary_ascending=True):
        q, term = query.casefold(), term.casefold()
        cache_key = (q, quality, column, ascending, field, term, secondary, secondary_ascending)
        if cache_key == self._cache_key:
            return self._cache_rows.copy()
        result = [r for r in self.records if (not q or any(q in v.casefold() for v in r)) and (quality != 1 or any(not v.strip() for v in r)) and (quality != 2 or self.counts[r] > 1) and (not 0 <= field < len(r) or term in r[field].casefold())]
        for column, ascending in ((secondary, secondary_ascending), (column, ascending)):
            if not 0 <= column < len(self.types):
                continue
            def key(r):
                v = r[column]
                if self.types[column] == 'numeric':
                    try:
                        n = float(v)
                        if math.isfinite(n):
                            return (0, n)
                    except ValueError:
                        pass
                    return (1, 0)
                return (0, v.casefold())
            result.sort(key=key, reverse=not ascending)
        self._cache_key = cache_key
        self._cache_rows = result
        return result.copy()

    @staticmethod
    def csv_text(columns, rows):
        out = io.StringIO(newline='')
        writer = csv.writer(out)
        writer.writerow(columns)
        writer.writerows(rows)
        return out.getvalue()
