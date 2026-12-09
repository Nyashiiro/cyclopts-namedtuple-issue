# Environment & Package Provenance

This document records the exact package artifacts, checksums, and pinned upstream source references used to reproduce and verify the issue across Pixi (`conda-forge`), standard venv (`PyPI`), and uv (`PyPI`) environments.

## Summary

- **Python**: `3.15.2` *(tested with Pixi, venv, and uv)*
- **Cyclopts**: `5.7.3`
- **Upstream Commit**: [`1e1be27c4751a414acc25961be1001f707bf3c4b`](https://github.com/BrianPugh/cyclopts/commit/1e1be27c4751a414acc25961be1001f707bf3c4b) (`v5.7.3`)

## 1. conda-forge Package (Pixi)

Installed package spec:

```text
conda-forge/noarch::cyclopts=5.7.3=pyh5ded981_0
```

- **Filename**: `cyclopts-5.7.3-pyh5ded981_0.conda`
- **Build string**: `pyh5ded981_0`
- **Build number**: `0`
- **Download URL**: https://conda.anaconda.org/conda-forge/noarch/cyclopts-5.7.3-pyh5ded981_0.conda
- **SHA-256**: `133e303501e9ad102581e9b0caf43e50884294614ca1469a8d164183f6975bd0`

*(Metadata recorded from the local Pixi environment's `conda-meta/cyclopts-5.7.3-pyh5ded981_0.json`.)*

## 2. PyPI Artifacts (`venv` and `uv`)

Installed package spec:

```text
cyclopts==5.7.3
```

### Pure-Python Wheel (used in `venv` and `uv`)

- **Filename**: `cyclopts-5.7.3-py3-none-any.whl`
- **SHA-256**: `c73c75ebabc27b1d609eb544a804d6a222d932e6759ac13442a2b3fa1b4ea74f`
- **Download URL**: https://files.pythonhosted.org/packages/58/ab/f4b517fb329d0988304c6f2c403adb6b4e11389b6512610947f79552e425/cyclopts-5.7.3-py3-none-any.whl

### Source Distribution

- **Filename**: `cyclopts-5.7.3.tar.gz`
- **SHA-256**: `c0bdfca229446ebb3e1d1e14b2bb05fd804ed19f0cb897d62435e19ec5dfc0e7`
- **Download URL**: https://files.pythonhosted.org/packages/90/ea/16c926fdd5e81261b9703d536d6ac4b111fa62be074b9f0a9e89639be356/cyclopts-5.7.3.tar.gz

## 3. Upstream Source Reference

Both the `v5.7.3` tag and GitHub Release point to commit `1e1be27c4751a414acc25961be1001f707bf3c4b`:

- **Commit**: https://github.com/BrianPugh/cyclopts/commit/1e1be27c4751a414acc25961be1001f707bf3c4b
- **Release**: https://github.com/BrianPugh/cyclopts/releases/tag/v5.7.3
- **Relevant source (`cyclopts/field_info.py#L264-L267`)**:
  https://github.com/BrianPugh/cyclopts/blob/1e1be27c4751a414acc25961be1001f707bf3c4b/cyclopts/field_info.py#L264-L267
