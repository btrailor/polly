# Meal Prep Routine Map

## 🗺️ System Overview: The Five Drawers
A high-friction-reduction system designed to eliminate "What's for dinner?" decisions. The goal is assembly, not invention.

**The Five Zones:**
1. **Grain Bin:** One cooked grain always ready (Quinoa, Brown Rice, White Rice, or Farro).
2. **Protein Lane:** Ready-to-eat proteins (Rotisserie chicken, eggs, tofu, canned beans).
3. **Produce Queue:** Pre-washed/cut vegetables (Greens, sturdy veg, frozen veg).
4. **Fifth Drawer (Finishers):** The "flavor" layer (Sauces, oils, nuts, cheese, pickles).
5. **Breakfast Shelf:** Morning staples (Eggs, yogurt, oats, frozen fruit).

**The Always-Ready Rule:**
Fridge must always contain: **1 Grain + 1 Protein + 2 Veg Colors + 1 Sauce.**

---

## 📂 Artifact Directory
| File | Purpose |
| :--- | :--- |
| `MEAL_PREP_SYSTEM.md` | The "Manual": Rules, rhythms (Sunday Reset/Wednesday Restock), and templates. |
| `GROCERY_LIST.md` | The "Source": Master list split by store (Costco bulk / Meijer fresh). |
| `sync_groceries_to_reminders.sh` | The "Pipe": Automation to push the source list to Apple Reminders. |
| `.context/STATE.md` | The "Log": Current project status and session history. |

---

## 🛠️ Tooling & Sync
**Correct Sync Path:**
Use `remindctl` via the shell script. 
- **Command:** `./sync_groceries_to_reminders.sh`
- **Mechanism:** Checks for existence of item in the "Groceries" list before adding to prevent duplicates.

**⚠️ The JXA Pitfall (Avoid):**
- **The Bug:** Previous attempts using JXA (JavaScript for Automation) failed to target the specific list correctly (`make` requires `at: listRef`), resulting in items being dumped into the default "To Do!" list.
- **The Symptom:** Duplicate entries across multiple lists.
- **The Fix:** Abandon JXA for this task; use `remindctl` which handles list targeting reliably.

---

## 🚀 Quick Lookup (Next Session)
- **To Edit List:** Modify `GROCERY_LIST.md` $\rightarrow$ Update `sync_groceries_to_reminders.sh` array $\rightarrow$ Run script.
- **To Sync:** `zsh projects/organize-everything/sync_groceries_to_reminders.sh`
- **To Check Health:** Verify the "Always-Ready Rule" in the fridge.
- **To Audit:** Check `STATE.md` for the latest rhythm captures.
