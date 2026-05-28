import json
import threading
from pathlib import Path
from typing import Optional


class ComponentLibrary:
    def __init__(self, library_dir: Optional[Path] = None):
        if library_dir is None:
            library_dir = Path(__file__).parent.parent / "component_library"
        self.library_dir = Path(library_dir)
        self.index_file = self.library_dir / "index.json"
        self.components_dir = self.library_dir / "components"
        self._lock = threading.Lock()
        self._cache: Optional[list[dict]] = None
        self._ensure_dirs()

    def _ensure_dirs(self):
        self.library_dir.mkdir(parents=True, exist_ok=True)
        self.components_dir.mkdir(parents=True, exist_ok=True)
        if not self.index_file.exists():
            self.index_file.write_text("[]", encoding="utf-8")

    def _load_index(self) -> list[dict]:
        if self._cache is None:
            self._cache = json.loads(self.index_file.read_text(encoding="utf-8"))
        return self._cache

    def _save_index(self, index: list[dict]):
        self.index_file.write_text(
            json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        self._cache = index

    def _jaccard_score(self, tags_a: list[str], tags_b: list[str]) -> float:
        set_a, set_b = set(tags_a), set(tags_b)
        if not set_a and not set_b:
            return 1.0
        if not set_a or not set_b:
            return 0.0
        return len(set_a & set_b) / len(set_a | set_b)

    def find_best_match(self, task: dict) -> tuple[Optional[str], float]:
        """Return (component_id, score). >=0.9 exact, 0.5-0.9 similar, <0.5 no match."""
        index = self._load_index()
        best_id: Optional[str] = None
        best_score = 0.0
        for entry in index:
            type_bonus = 0.3 if entry.get("chart_type") == task.get("chart_type") else 0.0
            tag_score = self._jaccard_score(
                entry.get("tags", []), task.get("tags", [])
            )
            score = min(1.0, tag_score + type_bonus)
            if score > best_score:
                best_score = score
                best_id = entry["id"]
        return best_id, best_score

    def _safe_component_path(self, component_id: str) -> Path:
        """Return the .html path for component_id, raising ValueError if outside components_dir."""
        path = (self.components_dir / f"{component_id}.html").resolve()
        if not path.is_relative_to(self.components_dir.resolve()):
            raise ValueError(f"Invalid component_id: '{component_id}'")
        return path

    def load_component(self, component_id: str) -> str:
        path = self._safe_component_path(component_id)
        if not path.exists():
            raise FileNotFoundError(f"Component '{component_id}' not found in library")
        return path.read_text(encoding="utf-8")

    def save_component(self, component_id: str, code: str, metadata: dict):
        path = self._safe_component_path(component_id)
        with self._lock:
            path.write_text(code, encoding="utf-8")
            index = self._load_index()
            index = [e for e in index if e["id"] != component_id]
            index.append({"id": component_id, "use_count": 0, **metadata})
            self._save_index(index)

    def increment_use(self, component_id: str):
        with self._lock:
            index = self._load_index()
            updated = False
            for entry in index:
                if entry["id"] == component_id:
                    entry["use_count"] = entry.get("use_count", 0) + 1
                    updated = True
                    break
            if updated:
                self._save_index(index)

    def list_components(self) -> list[dict]:
        return self._load_index()

    def get_component_meta(self, component_id: str) -> Optional[dict]:
        for entry in self._load_index():
            if entry["id"] == component_id:
                return entry
        return None
