#!/bin/bash
# Regenerate Quarry scenes 3-8 with anti-repetition fixes.
# Scene 2 was already generated successfully. Starting from scene 3.
# Continues to next scene even if one fails.
# Appends to existing regeneration log.

SCRIPTS_DIR="/Users/brettgershon/.openclaw/workspace/projects/the-loom/scripts"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOG_FILE="$SCRIPTS_DIR/../audits/regeneration-log.md"
SCENES_DIR="/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Underlight/Quarry/scenes"

cd "$SCRIPTS_DIR"

for SCENE_NUM in 3 4 5 6 7 8; do
    echo "" >> "$LOG_FILE"
    echo "## Scene $SCENE_NUM" >> "$LOG_FILE"
    echo "Started: $(date)" >> "$LOG_FILE"
    echo "" >> "$LOG_FILE"
    echo '```' >> "$LOG_FILE"

    # Run scene-dispatcher with --no-corpus to avoid Ollama model swap deadlock
    $PYTHON scene-dispatcher.py --project quarry --scene $SCENE_NUM --words 2000 --no-corpus 2>> "$LOG_FILE" 1>/dev/null
    EXIT_CODE=$?

    echo '```' >> "$LOG_FILE"
    echo "Exit code: $EXIT_CODE" >> "$LOG_FILE"

    # Check if scene file was created
    SCENE_FILE=$(ls "$SCENES_DIR"/${SCENE_NUM}-*.md 2>/dev/null | head -1)
    if [ -n "$SCENE_FILE" ]; then
        WORDS=$(grep "word_count:" "$SCENE_FILE" | head -1 | awk '{print $2}')
        OPENING=$(grep "opening_technique:" "$SCENE_FILE" | head -1 | sed 's/opening_technique: //')
        echo "File: $(basename "$SCENE_FILE")" >> "$LOG_FILE"
        echo "Words: $WORDS" >> "$LOG_FILE"
        echo "Opening technique: $OPENING" >> "$LOG_FILE"
        echo "Status: SUCCESS" >> "$LOG_FILE"
    else
        echo "Status: FAILED (no scene file written)" >> "$LOG_FILE"
    fi
    echo "" >> "$LOG_FILE"
done

echo "" >> "$LOG_FILE"
echo "## Summary (scenes 3-8)" >> "$LOG_FILE"
echo "Finished: $(date)" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"
echo "| Scene | Status | Words | Opening technique |" >> "$LOG_FILE"
echo "|-------|--------|-------|-------------------|" >> "$LOG_FILE"
for SCENE_NUM in 3 4 5 6 7 8; do
    SCENE_FILE=$(ls "$SCENES_DIR"/${SCENE_NUM}-*.md 2>/dev/null | head -1)
    if [ -n "$SCENE_FILE" ]; then
        WORDS=$(grep "word_count:" "$SCENE_FILE" | head -1 | awk '{print $2}')
        OPENING=$(grep "opening_technique:" "$SCENE_FILE" | head -1 | sed 's/opening_technique: //;s/"//g')
        echo "| $SCENE_NUM | ✅ | $WORDS | $OPENING |" >> "$LOG_FILE"
    else
        echo "| $SCENE_NUM | ❌ | - | - |" >> "$LOG_FILE"
    fi
done

echo "" >> "$LOG_FILE"
echo "All scenes processed. Check the log above for guardrail warnings." >> "$LOG_FILE"