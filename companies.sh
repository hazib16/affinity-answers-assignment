#!/usr/bin/env bash
#
# companies.sh
#
# Fetches the S&P 500 constituents CSV and prints each company's name,
# headquarters location, and founding year — sorted by founding year ascending.
#
# Output format:
#   Company Name | Location | Founded
#
# Requirements: curl, gawk, sort
#
# Note on CSV parsing:
#   The "Headquarters Location" field contains commas (e.g. "Austin, Texas"),
#   so naive comma-splitting breaks column alignment. gawk's FPAT handles
#   RFC 4180 quoted fields correctly.
#
# Note on the Founded column:
#   Some values are plain years (1902), some are "2013 (1888)" (spinoff year +
#   original). We extract the first 4-digit year in the field, which gives the
#   year the entity in the S&P 500 index was established.

CSV_URL="https://raw.githubusercontent.com/datasets/s-and-p-500-companies/refs/heads/main/data/constituents.csv"

curl -sf "$CSV_URL" \
| gawk '
    BEGIN { FPAT = "([^,]+)|(\"[^\"]+\")" }
    NR > 1 {
        name    = $2
        loc     = $5
        founded = $8

        # strip surrounding double-quotes added by FPAT for quoted fields
        gsub(/^"|"$/, "", name)
        gsub(/^"|"$/, "", loc)
        gsub(/^"|"$/, "", founded)

        # extract the first 4-digit sequence as the founding year
        if (match(founded, /[0-9]{4}/, yr)) {
            print yr[0] SUBSEP name SUBSEP loc
        }
    }
' \
| sort -t"$(printf '\034')" -k1,1n \
| awk -F"$(printf '\034')" '{ printf "%s | %s | %s\n", $2, $3, $1 }'
