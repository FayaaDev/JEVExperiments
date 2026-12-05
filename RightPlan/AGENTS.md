# RightPlan

- `jev-pilot-plan.md` defines the Saudi mobile-plan pilot. `plan.html` is its static ManFath explainer, not a working matcher. Keep the two aligned when the pilot changes. Open `plan.html` directly with its sibling `assets/` folder intact; there is no build or test command here.
- Every recommendation uses TypeSafe Jev to interpret the intake and choose among verified plans, even when recent usage is available. Keep the intake to one round. Show a conditional comparison when uncertainty changes the choice, and show temporary unavailability when Jev cannot respond.
- Supply Jev with dated provider facts and precomputed, VAT-inclusive scenario costs. Keep eligibility, explicit requirements, and price calculations grounded in provider terms.
- Load the repo-local `typesafe-ai` skill before changing Jev questions or making live API calls. For changes to the explainer’s branding, use `manfath-brand` and preserve the relative paths to the local logo and fonts. Keep `.env` out of the page and version control.
