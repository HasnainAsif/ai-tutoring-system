# Guidelines

## Business Requirements

### Personalized Curriculum Builder (Education)

"Our tutoring company serves students from grade 6–12. Each student has different gaps. We want a system where a tutor enters a student's recent test results and the system generates a personalized 4-week study plan with specific topics, practice problems sourced from free materials online, and weekly check-in questions."

`Client requirements`: Must align with standard curricula, adapt difficulty based on performance data, source only free educational materials, and explain its reasoning for topic sequencing.

## Common Guidelines

- Always confirm anything which is ambigious. Do not assume things.
- During following plan, always use your knowledge for which code to accept and which not to accept.
- You can disagree with snippets and could comeup with better code. But you have to explain, why you did this.
- Follow the plan from file docs/follow-plan-v1.md

## Pydantic v2

- Use `typing_extensions.TypedDict`, not `typing.TypedDict` — Pydantic v2 requires it on Python < 3.12.
- Structured output schemas (`with_structured_output`) must use `pydantic.BaseModel`, not TypedDicts.

## Code Requirements

- keep code simple and clean. Donot complicate things
- Use proper commenting wherever is needed. Avoid writing long comments. Keep it simple.
- use modular approach wherever required, do not duplicated code. Use common functions instead.
- touch code only, if its required
- think before doing anything
- Always explain what change you made and why you made
- Always verify results after implementing any feature, bug etc
- Always verify, any solution must match our business needs. Do not distract from business requirements.
- Use `uv` instead of regular `python` command
- Avoid writing long README.md files. keep it simple, readable, effective and effecient. Use less words to explain more. add what is this project, steps to run, architecture diagram etc...
