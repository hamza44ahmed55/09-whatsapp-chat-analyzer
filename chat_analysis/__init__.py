"""Read a WhatsApp export and say who talks, when, and what it could not read.

- parser     works out the shape of the file and reads it, keeping every line it
             could not understand instead of dropping it
- report     counts per person, per day and per hour, and measures reply times
- formatting the lines a person reads, in Arabic or English
- cli        arguments, exit codes and the JSON
"""

__version__ = "1.0.0"
