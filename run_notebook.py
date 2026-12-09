"""Execute this notebook's plain-Python cells and save their real stdout/stderr.

Usage: python run_notebook.py [path/to/homework.ipynb]
The notebook uses explicit print() calls, no IPython magics or rich display.
This runner needs no listening ports or background Jupyter kernel.
"""

import contextlib
import io
import os
from pathlib import Path
import sys
import traceback

import nbformat


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else 'homework.ipynb').resolve()
    notebook = nbformat.read(path, as_version=4)
    nbformat.validate(notebook)
    # Catch syntax errors before any expensive training or downloads.
    compiled = {
        index: compile(cell.source, f'{path.name}:cell-{index}', 'exec')
        for index, cell in enumerate(notebook.cells) if cell.cell_type == 'code'
    }
    # Clear all outputs first, including cells after a possible execution failure.
    for cell in notebook.cells:
        if cell.cell_type == 'code':
            cell.execution_count = None
            cell.outputs = []
    namespace = {'__name__': '__main__'}
    os.chdir(path.parent)
    execution_count = 0
    failed = False
    for index, cell in enumerate(notebook.cells):
        if cell.cell_type != 'code':
            continue
        execution_count += 1
        cell.execution_count = execution_count
        stdout, stderr = io.StringIO(), io.StringIO()
        error = None
        print(f'Executing code cell {execution_count} (notebook cell {index})', flush=True)
        try:
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exec(compiled[index], namespace)
        except Exception as exc:
            error = nbformat.v4.new_output(
                'error', ename=type(exc).__name__, evalue=str(exc),
                traceback=traceback.format_exc().splitlines(),
            )
            failed = True
        for name, stream in [('stdout', stdout), ('stderr', stderr)]:
            if stream.getvalue():
                cell.outputs.append(nbformat.v4.new_output('stream', name=name, text=stream.getvalue()))
                print(stream.getvalue(), end='', flush=True)
        if error is not None:
            cell.outputs.append(error)
            print('\n'.join(error.traceback), file=sys.stderr, flush=True)
            break
    notebook.metadata['execution_engine'] = {
        'name': 'sequential Python exec with captured stdout/stderr',
        'python': sys.version.split()[0],
        'runner': 'run_notebook.py',
    }
    nbformat.validate(notebook)
    nbformat.write(notebook, path)
    if failed:
        raise SystemExit(1)
    print(f'Saved {execution_count} executed code cells to {path.name}.', flush=True)


if __name__ == '__main__':
    main()
