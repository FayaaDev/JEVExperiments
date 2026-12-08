import { Plugin } from "@opencode/plugin/tui"

export default Plugin.define({
  id: "jevexperiments.howtorun",
  setup(context) {
    context.keymap.layer(() => ({
      mode: "global",
      commands: [{
        id: "jevexperiments.howtorun",
        title: "How to run JEV Experiments",
        slash: { name: "howtorun" },
        run: () => context.ui.dialog.alert({
          title: "How to run JEV Experiments",
          message: `There is no root runner. Run commands from the experiment directory.

JevTickets/:
  uv run --locked tickets --help
  uv run --locked tickets
Requires raw.xlsx, ticket-routing.json and the local model at /Volumes/WD/LLMs/jevar (or --model).

GroupStudy/:
  uv run classify_interactions.py
  uv run apply_usefulness_review.py
The review uses the classifier output and three usefulness-review JSON files.

See README.md and AGENTS.md for details.`,
        }),
      }],
    }))
  },
})
