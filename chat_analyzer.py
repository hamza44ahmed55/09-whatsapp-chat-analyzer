#!/usr/bin/env python3
"""Read a WhatsApp chat export: who talks, when, and what could not be read.

    python3 chat_analyzer.py summary --in chat.txt
    python3 chat_analyzer.py people  --in chat.txt --top 5
    python3 chat_analyzer.py days    --in chat.txt --csv days.csv
"""

import sys

from chat_analysis.cli import main

if __name__ == "__main__":
    sys.exit(main())
