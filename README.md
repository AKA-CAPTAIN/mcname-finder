# mcname finder

a small python cli that tries short minecraft usernames (3, 4 or 5 letters) and checks if they are free.

## run (this)

```bash
pip install -r requirements.txt
python namemc.py
```

the first line installs the packages. the second starts the tool.
it asks mojang's api about each name and prints the ones nobody uses yet.
do not run it too often: the api has rate limits.

## license

mit, copyright (c) 2026 aka-captain
