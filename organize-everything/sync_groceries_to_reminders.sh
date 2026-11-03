#!/bin/bash
# Sync the seed grocery list into Apple Reminders "Groceries" list.
# Uses remindctl (reliable). Does not duplicate items.

set -e

LIST="Groceries"

items=(
  "Quinoa, large bag"
  "Brown rice, large bag"
  "White rice, large bag"
  "Rolled oats, large container"
  "Rotisserie chicken (2)"
  "Frozen chicken thighs or breasts, large pack"
  "Eggs, 24-pack"
  "Greek yogurt, large tub"
  "Canned black beans, case"
  "Canned chickpeas, case"
  "Canned tuna, case"
  "Firm tofu, multi-pack"
  "Baby spinach or mixed greens, large tub"
  "Broccoli, 2 large bags"
  "Carrots, 5 lb bag"
  "Cucumbers, 3-pack"
  "Bell peppers, 6-pack"
  "Avocados, 5-pack"
  "Lemons, large bag"
  "Frozen berries, large bag"
  "Frozen mixed vegetables, large bag"
  "Frozen broccoli, large bag"
  "Bananas, 2 bunches"
  "Apples, large bag"
  "Butter, 2 packs"
  "Cheese block or shredded"
  "Milk or oat milk, 2 half-gallons"
  "Olive oil, large bottle"
  "Avocado oil or neutral oil"
  "Soy sauce or tamari"
  "Tahini"
  "Peanut butter or almond butter, large jar"
  "Honey"
  "Apple cider vinegar"
  "Rice vinegar"
  "Dijon mustard"
  "Mayonnaise"
  "Salt and black pepper"
  "Garlic powder"
  "Cumin"
  "Paprika"
  "Crushed red pepper"
  "Nuts/seeds mix: almonds, pumpkin seeds, sesame seeds"
  "Bread, 2 loaves for freezer"
  "Tortillas, large pack for freezer"
  "Fresh herbs: cilantro, parsley, or basil"
  "Cherry tomatoes"
  "Snap peas or green beans"
  "Red onion"
  "Green onion"
  "Fresh ginger"
  "Garlic bulb"
  "Mushrooms"
  "Zucchini or summer squash"
  "Bagged salad mix"
  "Soy sauce or tamari (small bottle)"
  "Sriracha or hot sauce"
  "Hummus"
  "Salsa"
  "Pickles"
  "Olives"
  "Feta or goat cheese (small)"
  "Cottage cheese"
  "Jam"
  "Coffee (if needed)"
  "Toilet paper (backup)"
)

# Ensure list exists
remindctl list "$LIST" --create --quiet 2>/dev/null || true

added=0
skipped=0

for item in "${items[@]}"; do
  if remindctl list "$LIST" --plain | grep -qxF "$item"; then
    skipped=$((skipped + 1))
  else
    remindctl add "$item" --list "$LIST" --quiet
    added=$((added + 1))
  fi
done

echo "Groceries list sync complete. Added: $added. Skipped (already exists): $skipped."
