# Publishing

The public repository must be created from a clean export, not by making a
private repository public.

Branch protection does not hide other branches. The public repository should
contain only `main`.

Recommended public repository setup:

- require pull requests into `main`
- require CI
- block force pushes
- block branch deletion
- require conversation resolution
- limit direct pushes
- delete branches after merge

Generate a public copy:

```bash
python scripts/export_public_repo.py --dry-run
python scripts/export_public_repo.py --output ../prospectsift-public
```

Then create an independent repository named `prospectsift`, add it as a remote
inside the exported folder, and push only `main`.

```bash
cd ../prospectsift-public
git remote add origin <PUBLIC_REPO_URL>
git push -u origin main
```

Never use `git push --all`, `git push --mirror`, or `git push --tags` for this migration.
