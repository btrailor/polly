#!/bin/bash
# Norns domain state generator
echo "{
  \"domain\": \"norns\",
  \"timestamp\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",
  \"projects_dir\": \"$HOME/norns/projects\"
}"