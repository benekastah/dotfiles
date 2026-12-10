# Personal-machine setup. Not sourced by default: add this line to ~/.zshrc.local
# on each computer that should have it (not the work one):
#   [[ -f ~/.config/personal/personal.zsh ]] && . ~/.config/personal/personal.zsh

# Register the personal MCP servers with Claude Code (user scope). Run once per machine.
personal-mcp-setup() {
  local name
  for name in reverb ebay; do
    claude mcp get "pipeworx-$name" >/dev/null 2>&1 && continue
    claude mcp add --scope user "pipeworx-$name" -- \
      npx -y mcp-remote "https://gateway.pipeworx.io/$name/mcp"
  done
}
