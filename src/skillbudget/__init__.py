"""skillbudget — keep your AI agent's always-loaded context under a token budget.

Statically measures the token cost of the context that loads on *every* turn
(CLAUDE.md, skill frontmatter/descriptions, always-apply Cursor rules) and fails
CI when it exceeds a budget — so your agent's working memory doesn't quietly fill
up with instructions before the user says anything.

By Mujin Labs.
"""

__version__ = "0.1.0"
