"""Day 1 assessment entry point."""

from collections.abc import Iterable
from subprocess import TimeoutExpired

from .collectors import QUERIES, CollectionFailure, collect_windows
from .models import CollectionError, Evidence


class CollectorAgent:
    def collect(self, sources: Iterable[str] = QUERIES) -> list[Evidence]:
        records = []
        for source in sources:
            if source not in QUERIES:
                error = CollectionError("unknown_source", "Unknown collection source.")
            else:
                try:
                    records.append(Evidence(source, collect_windows(source)))
                    continue
                except CollectionFailure as exc:
                    error = exc.error
                except TimeoutExpired:
                    error = CollectionError("timeout", "Windows query timed out.")
                except PermissionError:
                    error = CollectionError("permission_denied", "Permission denied.")
                except FileNotFoundError:
                    error = CollectionError("unavailable", "Windows PowerShell unavailable.")
                except OSError:
                    error = CollectionError("query_failed", "Could not run Windows query.")
                except ValueError:
                    error = CollectionError("invalid_response", "Unexpected Windows response.")
            records.append(Evidence(source, [], error))
        return records
