# 250123063.py
"""
Delphi PokerBot

This bot plays a simplified version of poker.

Team Members:
  - Tejas Agarwal
  - Rudrajeet Pal
  - Anuj Sharma
"""

import json
import sys
from typing import List, Tuple


# -------------------------
# 1. Basic card utilities
# -------------------------

# Ranks from lowest to highest. T = 10, J = Jack, Q = Queen, K = King, A = Ace.
RANKS = "23456789TJQKA"
# Map rank character -> numeric value (2..14)
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}  # 2..14 (A=14)


def parse_card(card_str: str) -> Tuple[int, str]:
    """
    Convert a string like "AH" or "7D" into (rank_value, suit).

    Example:
        "AH" -> (14, 'H')
        "7D" -> (7, 'D')

    card_str[0]: rank in "23456789TJQKA"
    card_str[1]: suit in "CDHS"  (Clubs, Diamonds, Hearts, Spades)
    """
    return RANK_VALUE[card_str[0]], card_str[1]


def is_straight_3(rank_values: List[int]) -> Tuple[bool, int]:
    """
    Check if 3 cards form a straight under our custom rules.

    Rules:
      - 3 cards are a straight if they are in sequence.
      - A can be:
          * LOW in A-2-3  (treated as the LOWEST straight)
          * HIGH in Q-K-A (treated as the highest normal case)
      - Return:
          (is_straight: bool, high_card_value_for_straight: int)

    Examples:
      [2, 3, 4]    -> (True, 4)
      [12, 13, 14] -> Q-K-A -> (True, 14)
      [14, 2, 3]   -> A-2-3 -> (True, 3)  (lowest straight)
    """
    r = sorted(rank_values)

    # Normal consecutive: x, x+1, x+2
    if r[0] + 1 == r[1] and r[1] + 1 == r[2]:
        return True, r[2]

    # A-2-3 special: {14,2,3} -> treat as straight with high=3
    if set(r) == {14, 2, 3}:
        return True, 3

    return False, 0


# --------------------------------------
# 2. Hand category evaluation (3 cards)
# --------------------------------------

"""
Hand is always: your 2 hole cards + 1 community card = 3 cards.

We classify them into 6 categories (from weakest to strongest):

  0: HIGH CARD
  1: PAIR
  2: FLUSH
  3: STRAIGHT
  4: TRIPS  (Three of a kind)
  5: STRAIGHT FLUSH

And the *global ranking* is:

  STRAIGHT_FLUSH (5) > TRIPS (4) > STRAIGHT (3) > FLUSH (2) > PAIR (1) > HIGH_CARD (0)

This function only returns the category index 0..5,
not the tie-break details (you don't strictly need tie-breaks inside your bot).
"""


def hand_category(hole: List[str], table: str) -> int:
    """
    Compute the hand category for your 3-card hand.

    Input:
        hole  = ["AS", "TD"], etc. (your two private cards)
        table = "7H"           (community card)

    Returns:
        0..5 as defined above.
    """
    cards = hole + [table]
    rank_values, suits = zip(*[parse_card(c) for c in cards])
    flush = len(set(suits)) == 1  # True if all 3 suits are the same

    # Count how many times each rank appears
    counts = {}
    for v in rank_values:
        counts[v] = counts.get(v, 0) + 1

    straight, _ = is_straight_3(list(rank_values))

    if straight and flush:
        return 5  # Straight Flush
    if 3 in counts.values():
        return 4  # Trips
    if straight:
        return 3  # Straight
    if flush:
        return 2  # Flush
    if 2 in counts.values():
        return 1  # Pair
    return 0      # High Card


# ----------------------------------------
# 3. Scoring summary (for your reference)
# ----------------------------------------
"""
IMPORTANT: these are the points awarded PER ROUND
depending on the actions and showdown result.

Notation:
  - "Showdown" means nobody folded: cards are compared.
  - result = which player wins the hand, not part of your code directly.

Fold scenarios (no showdown):
  P1: FOLD, P2: FOLD  ->  (0, 0)
  P1: FOLD, P2: CALL  ->  (-1, +2)
  P1: FOLD, P2: RAISE ->  (-1, +3)
  P1: CALL, P2: FOLD  ->  (+2, -1)
  P1: RAISE, P2: FOLD ->  (+3, -1)

Showdown scenarios (someone has better hand):
  Both CALL:
    - P1 wins: (+2, -2)
    - P2 wins: (-2, +2)

  P1 RAISE, P2 CALL:
    - P1 wins: (+3, -2)
    - P2 wins: (-3, +2)

  P1 CALL, P2 RAISE:
    - P1 wins: (+2, -3)
    - P2 wins: (-2, +3)

  P1 RAISE, P2 RAISE (High-Risk round):
    - P1 wins: (+3, -3)
    - P2 wins: (-3, +3)

Any showdown where hands are *exactly* identical:
  -> (0, 0)

Your bot does NOT see the opponent's current action,
but it CAN see opponent action frequencies over previous rounds
(via `opponent_stats`).
Use this to think in terms of EXPECTED VALUE (EV), not just raw hand strength.
"""


# -----------------------------------
# 4. Main strategy function to edit
# -----------------------------------

def hand_score(cards) -> tuple[int, tuple[int, ...]]:
    """
    Computes the hand score for a given hand. The first element of the tuple
    is the category of the hand, and the second element is a tuple of
    primary strengths (ranks of cards).
    
    Returns:
        (category, primary_strength_list)

    Higher tuple wins naturally in Python comparison
    """

    rank_values: tuple[int, ...]
    suits: tuple[str, ...]

    rank_values, suits = zip(*[parse_card(c) for c in cards])
    counts: dict[int, int] = {}
    for v in rank_values:
        counts[v] = counts.get(v,0)+1

    straight, straight_high = is_straight_3(list(rank_values))
    flush = len(set(suits)) == 1

    if straight and flush:
        return (5, (straight_high, ))

    if 3 in counts.values():
        # trips strength = rank value of the trip
        trip_rank = max(counts, key=lambda x: counts[x])
        return (4, (trip_rank, ))

    if straight:
        return (3, (straight_high, ))

    if flush:
        # compare highest → lowest
        return (2, tuple(sorted(rank_values, reverse=True)))

    if 2 in counts.values():
        pair_rank = max(counts, key=lambda x: counts[x] if counts[x]==2 else -1)
        kicker = max([v for v in rank_values if v != pair_rank])
        return (1, (pair_rank, kicker))

    return (0, tuple(sorted(rank_values, reverse=True)))


import itertools

def calculate_outcomes(hole, table) -> tuple[int, int, int]:
    """
    Performs a Monte Carlo simulation to count win/tie/loss outcomes.
    Returns:
        (wins, ties, losses)
        wins = number of opponent hands that our hand beats
        ties = number of opponent hands that our hand ties with
        losses = number of opponent hands that our hand loses to
    """
    our_cards = hole + [table]
    our_score = hand_score(our_cards)

    # Remaining deck
    used = set(our_cards)
    deck = [r+s for r in RANKS for s in "CDHS" if (r+s) not in used]

    wins = 0
    ties = 0
    losses = 0

    for c1, c2 in itertools.combinations(deck,2):
        opp_cards = [c1,c2,table]
        opp_score = hand_score(opp_cards)

        if our_score > opp_score:
            wins += 1
        elif opp_score == our_score:
            ties += 1
        else:
            losses += 1

    return (wins , ties , losses)



def decide_action(state: dict) -> str:
    """
    Decides the action to take based on the current state.
    Process:
      - Compute the hand score for our hand.
      - Calculate win/tie/loss outcomes using Monte Carlo simulation.
      - Use the outcomes to determine the action.
      - Return the action.
    """

    # 1) Extract basic information
    hole = state["your_hole"]
    table = state["table_card"]

    category = hand_category(hole, table)
    
    is_strong = (category >= 3)

    # Strong hands: ALWAYS RAISE
    if is_strong:
        return "RAISE"
    else:
        # Calculate win/tie/loss outcomes using Monte Carlo simulation
        wins, ties, losses = calculate_outcomes(hole, table)

        # Thresholds, which are tuned and optimised by a separate script
        x = 0.48
        y = 0.21

        win_or_tie_probability = wins/(wins+ties+losses)

        if win_or_tie_probability >= x:
            return "RAISE"
        elif win_or_tie_probability < y:
            return "FOLD"
        else:
            return "CALL"


# -----------------------------
# 5. I/O glue (do not touch)
# -----------------------------

def main():
    """
    DO NOT modify this unless you know what you're doing.

    It:
      - Reads one JSON object from stdin.
      - Calls decide_action(state).
      - Writes {"action": "..."} as JSON to stdout.
    """
    raw = sys.stdin.read().strip()
    try:
        state = json.loads(raw) if raw else {}
    except Exception:
        state = {}

    action = decide_action(state)

    # Safety check: default to CALL if something invalid is returned
    if action not in {"FOLD", "CALL", "RAISE"}:
        action = "CALL"

    sys.stdout.write(json.dumps({"action": action}))


if __name__ == "__main__":
    main()