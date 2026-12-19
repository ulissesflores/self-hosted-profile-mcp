# Records the offline consent-filter demo. Run from the repository root: vhs assets/demo/consent-filter-dark.tape
Output assets/demo/consent-filter-dark.gif
Set Shell "bash"
Set FontSize 16
Set Width 1100
Set Height 430
Set Padding 20
Set Theme "Dracula"
Set TypingSpeed 45ms
Env PS1 "$ "
Hide
Type "clear" Enter
Show
Type "uv run python examples/demo.py" Sleep 600ms Enter
Sleep 9s
