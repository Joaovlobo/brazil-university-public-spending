"""Compatibilidade: prefira `uv run public-spending <comando>`."""

from public_spending.cli import main

if __name__ == "__main__":
    main()
