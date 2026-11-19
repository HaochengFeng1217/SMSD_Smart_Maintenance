"""Execute the EDA with the invoking Python, never an unrelated global kernel."""
import json
import os
import sys
import tempfile
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    # Keep runtime caches local to the ignored virtual environment.
    runtime = root / ".venv" / "eda-runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(runtime / "matplotlib"))
    os.environ.setdefault("IPYTHONDIR", str(runtime / "ipython"))
    import nbformat
    from nbclient import NotebookClient
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager

    path = root / "ml/notebooks/EDA.ipynb"
    notebook = nbformat.read(path, as_version=4)
    with tempfile.TemporaryDirectory(dir=runtime) as temp:
        kernels = Path(temp)
        spec = kernels / "smsd-ml"
        spec.mkdir()
        (spec / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "SMSD ML", "language": "python"
        }))
        manager = KernelManager(kernel_name="smsd-ml",
            kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels)]))
        NotebookClient(notebook, km=manager, timeout=180,
                       resources={"metadata": {"path": str(root)}}).execute(cleanup_kc=True)
    nbformat.validate(notebook)
    # Only replace the checked-in notebook after every cell succeeds.
    nbformat.write(notebook, path)
    print(f"Executed and validated {path.relative_to(root)} with {sys.version.split()[0]}")


if __name__ == "__main__":
    main()
