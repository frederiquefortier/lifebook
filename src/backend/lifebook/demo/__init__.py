"""A runnable demonstration on invented data, so the pipeline can be checked by a stranger.

The real corpus is private and gitignored, which leaves the repo unverifiable: the claims in
the README have nothing behind them that a reader can execute. This package ships a fake
French corpus built to hit the awkward shapes the real one has, and runs the pipeline over it.

Nothing here reads or writes life.db.
"""
