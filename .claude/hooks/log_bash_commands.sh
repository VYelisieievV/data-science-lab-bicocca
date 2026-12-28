#!/usr/bin/env bash
input=$(cat)

if command -v jq >/dev/null 2>&1; then
  status=$(
    jq -r '
      if ((.tool_response? | type) == "object") then
        if (.tool_response.interrupted // false) then
          "interrupted"
        elif (.tool_response.isError // .tool_response.is_error // false) then
          "error"
        elif (((.tool_response.exit_code? // .tool_response.exitCode?) | type) == "number") then
          "exit_" + ((.tool_response.exit_code? // .tool_response.exitCode?) | tostring)
        else
          "ok"
        end
      else
        "ok"
      end
    ' <<< "$input" 2>/dev/null
  )
  [ -n "$status" ] || status="ok"
else
  status="unknown"
fi

# Retain the outcome only. Commands and tool payloads can contain private data.
ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
printf '{"ts":"%s","status":"%s"}\n' "$ts" "$status" >> "$(dirname "$0")/../audit.jsonl"

exit 0
