# AI Tutoring System — V4 Build Checklist (monorepo skeleton)

Adds `infra/` and `.github/workflows/` placeholders to complete the monorepo structure.
Run after follow-plan-v3.md.

By this point the repo looks like:
```
ai-tutoring-system/
├── backend/                  # done in follow-plan-v3.md
├── frontend/                 # done in follow-plan-v3.md
├── infra/                    # this plan — Terraform, implemented in follow-plan-v5.md
├── .github/
│   └── workflows/            # this plan — CI/CD, implemented in follow-plan-v5.md
├── docs/
└── README.md
```

---

## STEP 1 — Create infra/ placeholder

> Terraform implementation planned in follow-plan-v5.md.
> Modules will cover: backend deployment (ECS/Cloud Run) + frontend deployment (Vercel/S3+CF).

- [ ] **1.1** Create `infra/README.md`:
  ```
  # Infrastructure
  Terraform — to be implemented in follow-plan-v5.md.
  Planned modules: infra/modules/backend/  infra/modules/frontend/
  ```

---

## STEP 2 — Create .github/workflows/ placeholders

> Full CI/CD planned in follow-plan-v5.md.
> Each workflow triggers only on changes in its own directory via path filters.

- [ ] **2.1** Create `.github/workflows/backend.yml`:
  ```yaml
  # Planned: uv sync, pytest, build Docker image, deploy
  # Implementation: follow-plan-v5.md
  name: backend
  on:
    push:
      paths: ["backend/**"]
  jobs:
    placeholder:
      runs-on: ubuntu-latest
      steps:
        - run: echo "backend CI — not yet implemented"
  ```

- [ ] **2.2** Create `.github/workflows/frontend.yml`:
  ```yaml
  # Planned: npm ci, lint, build, deploy
  # Implementation: follow-plan-v5.md
  name: frontend
  on:
    push:
      paths: ["frontend/**"]
  jobs:
    placeholder:
      runs-on: ubuntu-latest
      steps:
        - run: echo "frontend CI — not yet implemented"
  ```

- [ ] **2.3** Create `.github/workflows/infra.yml`:
  ```yaml
  # Planned: terraform fmt, validate, plan, apply
  # Implementation: follow-plan-v5.md
  name: infra
  on:
    push:
      paths: ["infra/**"]
  jobs:
    placeholder:
      runs-on: ubuntu-latest
      steps:
        - run: echo "infra CI — not yet implemented"
  ```

---

## STEP 3 — Verification

- [ ] **3.1** `infra/README.md` committed
- [ ] **3.2** All 3 workflow files committed — confirm GitHub shows them under Actions tab
