#!/usr/bin/env python3
"""
Balanced dice predictor that mirrors the logic in `Colonist Balanced Dice.js`.

Source-of-truth policy:
- This script intentionally implements only the behavior present in that JS file.
- No external dice heuristics are used.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Dict, List

PLAYER_NAMES = ["Annabeth", "Bob", "Charlie", "Joker"]


@dataclass
class WeightedDiceBucket:
    total_dice: int
    cards_left_for_total: int
    probability_weighting: float
    recently_rolled_count: int


class BalancedDicePredictor:
    def __init__(self, number_of_players: int = 4) -> None:
        self.minimum_cards_before_reshuffling = 13
        self.probability_reduction_for_recently_rolled = 0.34
        self.probability_reduction_for_seven_streaks = 0.4

        self.number_of_players = number_of_players

        self.weighted_dice_deck: List[WeightedDiceBucket] = []
        self.cards_left_in_deck = 0

        self.recent_rolls: List[int] = []
        self.maximum_recent_roll_memory = 5

        self.seven_streak_player_index = -1
        self.seven_streak_count = 0
        self.total_sevens_rolled_by_player: Dict[int, int] = {}

        self._init_weighted_dice_deck()
        self._reshuffle_weighted_dice_deck()
        self._update_weighted_dice_deck_probabilities()

    @staticmethod
    def _standard_total_counts() -> Dict[int, int]:
        return {
            2: 1,
            3: 2,
            4: 3,
            5: 4,
            6: 5,
            7: 6,
            8: 5,
            9: 4,
            10: 3,
            11: 2,
            12: 1,
        }

    def _init_weighted_dice_deck(self) -> None:
        self.weighted_dice_deck = []
        for total in range(2, 13):
            self.weighted_dice_deck.append(
                WeightedDiceBucket(
                    total_dice=total,
                    cards_left_for_total=0,
                    probability_weighting=0.0,
                    recently_rolled_count=0,
                )
            )

    def _reshuffle_weighted_dice_deck(self) -> None:
        standard_counts = self._standard_total_counts()
        for bucket in self.weighted_dice_deck:
            bucket.cards_left_for_total = standard_counts[bucket.total_dice]
        self.cards_left_in_deck = 36

    def _update_weighted_dice_deck_probabilities(self) -> None:
        for bucket in self.weighted_dice_deck:
            bucket.probability_weighting = bucket.cards_left_for_total / self.cards_left_in_deck

    def _adjust_weighted_dice_deck_based_on_recent_rolls(self) -> None:
        for bucket in self.weighted_dice_deck:
            probability_reduction = (
                bucket.recently_rolled_count * self.probability_reduction_for_recently_rolled
            )
            probability_multiplier = 1 - probability_reduction
            bucket.probability_weighting *= probability_multiplier
            if bucket.probability_weighting < 0:
                bucket.probability_weighting = 0.0

    def _init_total_sevens(self, player_index: int) -> None:
        if player_index in self.total_sevens_rolled_by_player:
            return
        self.total_sevens_rolled_by_player[player_index] = 0

    def _get_total_sevens_rolled(self) -> int:
        return sum(self.total_sevens_rolled_by_player.values())

    def _get_streak_adjustment_constant(self, player_index: int) -> float:
        is_streak_for_or_against_player = (
            -1 if self.seven_streak_player_index == player_index else 1
        )
        return (
            self.probability_reduction_for_seven_streaks
            * self.seven_streak_count
            * is_streak_for_or_against_player
        )

    def _get_seven_imbalance_adjustment(self, player_index: int) -> float:
        total_sevens = self._get_total_sevens_rolled()
        if total_sevens < len(self.total_sevens_rolled_by_player):
            return 1.0

        sevens_per_player = self.total_sevens_rolled_by_player.get(player_index, 0)
        percentage_of_total_sevens = sevens_per_player / total_sevens
        ideal_percentage_of_total_sevens = 1 / len(self.total_sevens_rolled_by_player)

        adjustment_because_of_sevens_imbalance = 1 + (
            (ideal_percentage_of_total_sevens - percentage_of_total_sevens)
            / ideal_percentage_of_total_sevens
        )
        return adjustment_because_of_sevens_imbalance

    def _adjust_seven_probability_based_on_sevens(self, player_index: int) -> None:
        if self.number_of_players < 2:
            return

        streak_adjustment_percentage = self._get_streak_adjustment_constant(player_index)
        player_sevens_adjustment_percentage = self._get_seven_imbalance_adjustment(
            player_index
        )

        seven_probability_adjustment = (
            1 * player_sevens_adjustment_percentage + streak_adjustment_percentage
        )

        minimum_adjustment = 0
        maximum_adjustment = 2
        if seven_probability_adjustment < minimum_adjustment:
            seven_probability_adjustment = minimum_adjustment
        if seven_probability_adjustment > maximum_adjustment:
            seven_probability_adjustment = maximum_adjustment

        seven_index = 7 - 2
        self.weighted_dice_deck[seven_index].probability_weighting *= seven_probability_adjustment

    def _update_recently_rolled(self) -> None:
        total_dice_five_rolls_ago = self.recent_rolls[0]
        self.weighted_dice_deck[total_dice_five_rolls_ago - 2].recently_rolled_count -= 1
        del self.recent_rolls[0]

    def _update_seven_rolls(self, player_index: int) -> None:
        sevens_rolled_by_player = self.total_sevens_rolled_by_player.get(player_index, 0)
        self.total_sevens_rolled_by_player[player_index] = sevens_rolled_by_player + 1

        if player_index == self.seven_streak_player_index:
            self.seven_streak_count += 1
            return

        self.seven_streak_player_index = player_index
        self.seven_streak_count = 1

    def prepare_probabilities_for_player(self, player_index: int) -> Dict[int, float]:
        self._init_total_sevens(player_index)

        if self.cards_left_in_deck < self.minimum_cards_before_reshuffling:
            self._reshuffle_weighted_dice_deck()

        self._update_weighted_dice_deck_probabilities()
        self._adjust_weighted_dice_deck_based_on_recent_rolls()
        self._adjust_seven_probability_based_on_sevens(player_index)

        total_probability_weight = sum(
            bucket.probability_weighting for bucket in self.weighted_dice_deck
        )

        normalized_probabilities: Dict[int, float] = {}
        for bucket in self.weighted_dice_deck:
            if total_probability_weight <= 0:
                normalized_probabilities[bucket.total_dice] = 0.0
            else:
                normalized_probabilities[bucket.total_dice] = (
                    bucket.probability_weighting / total_probability_weight
                )

        return normalized_probabilities

    def apply_observed_roll(self, rolled_total: int, player_index: int) -> None:
        bucket = self.weighted_dice_deck[rolled_total - 2]
        if bucket.cards_left_for_total <= 0:
            raise ValueError(
                f"Invalid observed roll for current deck state: total {rolled_total} has no cards left."
            )

        bucket.cards_left_for_total -= 1
        self.recent_rolls.append(bucket.total_dice)
        bucket.recently_rolled_count += 1
        self.cards_left_in_deck -= 1

        if len(self.recent_rolls) > self.maximum_recent_roll_memory:
            self._update_recently_rolled()

        if bucket.total_dice == 7:
            self._update_seven_rolls(player_index)

    def cards_left_for_total(self, total: int) -> int:
        return self.weighted_dice_deck[total - 2].cards_left_for_total

    def turns_remaining_for_reshuffle(self) -> int:
        # Reshuffle occurs at the start of a turn when cards_left_in_deck < 13.
        return max(self.cards_left_in_deck - (self.minimum_cards_before_reshuffling - 1), 0)


def parse_roll_input(raw: str) -> int:
    text = raw.strip()
    if not text:
        raise ValueError("Empty input.")

    # Allow total directly, e.g. "8"
    if text.isdigit():
        total = int(text)
        if 2 <= total <= 12:
            return total
        raise ValueError("Total must be between 2 and 12.")

    # Allow two dice values, e.g. "3 5" or "3,5"
    normalized = text.replace(",", " ")
    parts = [p for p in normalized.split() if p]
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        raise ValueError("Enter either a total (2-12) or two dice values (1-6 1-6).")

    dice1 = int(parts[0])
    dice2 = int(parts[1])
    if not (1 <= dice1 <= 6 and 1 <= dice2 <= 6):
        raise ValueError("Each die must be between 1 and 6.")

    return dice1 + dice2


def parse_probability_query(raw: str) -> int:
    text = raw.strip().lower()
    if not text.startswith("p"):
        raise ValueError("Probability query must start with 'p'.")

    total_text = text[1:].strip()
    if not total_text.isdigit():
        raise ValueError("Use format p<total>, e.g. p7 or p11.")

    total = int(total_text)
    if not (2 <= total <= 12):
        raise ValueError("Queried total must be between 2 and 12.")
    return total


def compute_occurrence_distribution_horizon(
    predictor: BalancedDicePredictor,
    turn_index: int,
    target_total: int,
    horizon: int,
) -> List[float]:
    # Probability mass for exactly k occurrences of target_total in next `horizon` turns.
    distribution = [0.0 for _ in range(horizon + 1)]

    def dfs(
        state: BalancedDicePredictor,
        current_turn_index: int,
        depth: int,
        target_hits: int,
        path_probability: float,
    ) -> None:
        if depth == horizon:
            distribution[target_hits] += path_probability
            return

        player_index = current_turn_index % 4
        probabilities = state.prepare_probabilities_for_player(player_index)

        for total in range(2, 13):
            probability = probabilities[total]
            if probability <= 0:
                continue
            if state.cards_left_for_total(total) <= 0:
                continue

            next_state = copy.deepcopy(state)
            next_state.apply_observed_roll(total, player_index)
            dfs(
                next_state,
                current_turn_index + 1,
                depth + 1,
                target_hits + (1 if total == target_total else 0),
                path_probability * probability,
            )

    dfs(
        state=copy.deepcopy(predictor),
        current_turn_index=turn_index,
        depth=0,
        target_hits=0,
        path_probability=1.0,
    )
    return distribution


def compute_at_least_once_by_horizon(
    predictor: BalancedDicePredictor,
    turn_index: int,
    target_total: int,
    max_horizon: int,
) -> List[float]:
    # Index N gives: P(target occurs at least once in next N turns).
    at_least_once = [0.0 for _ in range(max_horizon + 1)]
    at_least_once[0] = 0.0

    for horizon in range(1, max_horizon + 1):
        distribution = compute_occurrence_distribution_horizon(
            predictor=predictor,
            turn_index=turn_index,
            target_total=target_total,
            horizon=horizon,
        )
        at_least_once[horizon] = sum(distribution[1:])

    return at_least_once


def print_probability_query_results(
    queried_total: int,
    immediate_probability: float,
    exact_distribution_4_turns: List[float],
    at_least_once_by_horizon: List[float],
) -> None:
    exact_once = exact_distribution_4_turns[1]
    exact_twice = exact_distribution_4_turns[2]
    exact_thrice = exact_distribution_4_turns[3]
    exact_four = exact_distribution_4_turns[4]

    at_least_once = exact_once + exact_twice + exact_thrice + exact_four
    at_least_twice = exact_twice + exact_thrice + exact_four
    at_least_thrice = exact_thrice + exact_four
    at_least_four = exact_four

    print()
    print("=" * 66)
    print("=" * 66)
    print(f"{f'PROBABILITY QUERY RESULTS - TOTAL {queried_total:02d}':^66}")
    print("=" * 66)
    print(f"{'Immediate roll':<52} {immediate_probability * 100:>11.2f} %")
    print()
    print(f"{'In 4 turns':<14} {'EXACT':>10}  {'AT LEAST':>10}")
    print(f"{'-' * 14} {'-' * 10}  {'-' * 10}")
    print(f"{'4 time(s)':<14} {exact_four * 100:>8.2f} %  {at_least_four * 100:>8.2f} %")
    print(f"{'3 time(s)':<14} {exact_thrice * 100:>8.2f} %  {at_least_thrice * 100:>8.2f} %")
    print(f"{'2 time(s)':<14} {exact_twice * 100:>8.2f} %  {at_least_twice * 100:>8.2f} %")
    print(f"{'1 time(s)':<14} {exact_once * 100:>8.2f} %  {at_least_once * 100:>8.2f} %")
    print()
    meter_width = 20
    first_col = "At least once in"
    print(f"{first_col:<16}  {'Probability':>11}  {'Meter':<{meter_width + 2}}")
    print(f"{'-' * 16}  {'-' * 11}  {'-' * (meter_width + 2)}")
    for horizon, probability in enumerate(at_least_once_by_horizon[1:], start=1):
        filled = int(round(probability * meter_width))
        if filled < 0:
            filled = 0
        if filled > meter_width:
            filled = meter_width
        empty = meter_width - filled
        bar = "[" + ("#" * filled) + ("." * empty) + "]"
        print(f"{f'{horizon} turn':<16}  {probability * 100:>10.2f} %  {bar}")
    print("=" * 66)


def print_prediction_table(
    turn_number: int,
    player_index: int,
    predictor: BalancedDicePredictor,
    normalized_probabilities: Dict[int, float],
) -> None:
    player_name = PLAYER_NAMES[player_index]
    print()
    print("=" * 66)
    print(f"{f'TURN {turn_number:02d} SNAPSHOT':^66}")
    print("=" * 66)
    print("=" * 66)
    print("Current Turn Snapshot")
    print("-" * 66)
    print(f"{'Current player':<32}: {player_name}")
    print(f"{'Total cards in deck':<32}: {predictor.cards_left_in_deck}")
    print(
        f"{'Turns remaining for reshuffle':<32}: "
        f"{predictor.turns_remaining_for_reshuffle()}"
    )
    print()
    print("Next Roll Distribution")
    print(f"{'Total':>5}  {'Probability':>12}  {'Cards Left':>10}")
    print(f"{'-' * 5}  {'-' * 12}  {'-' * 10}")

    for total in range(2, 13):
        probability = normalized_probabilities[total]
        cards_left_for_total = predictor.cards_left_for_total(total)
        print(f"{total:>5}  {probability * 100:>11.2f} %  {cards_left_for_total:>10}")
    print("=" * 66)


def main() -> None:
    predictor = BalancedDicePredictor(number_of_players=4)
    turns_taken = 0
    history: List[tuple[BalancedDicePredictor, int, int]] = []

    print("Balanced Dice Predictor (based only on Colonist Balanced Dice.js)")
    print("Players in default order: 1=Annabeth, 2=Bob, 3=Charlie, 4=Joker.")
    print("Choose the starting player as 1, 2, 3, or 4 (mandatory).")
    print("Input each observed roll as either total (2-12) or pair (d1 d2).")
    print("Use p<total> (example: p7) to run a 4-turn probability query without advancing turn.")
    print("Use 'z' to undo the previous turn.")
    print("Type 'q' to quit.")

    while True:
        start_raw = input("Starting player (1-4): ").strip()
        if start_raw in {"1", "2", "3", "4"}:
            turn_index = int(start_raw) - 1
            break
        print("Invalid starting player. Enter exactly one of: 1, 2, 3, 4.")

    while True:
        player_index = turn_index % 4
        probabilities = predictor.prepare_probabilities_for_player(player_index)
        print_prediction_table(turns_taken + 1, player_index, predictor, probabilities)
        while True:
            raw = input("Enter observed roll: ").strip()
            if raw.lower() in {"q", "quit", "exit"}:
                print("Exiting.")
                return

            try:
                if raw.strip().lower() == "z":
                    if not history:
                        print("No previous turn to undo.")
                        continue
                    predictor, turn_index, turns_taken = history.pop()
                    print("Undid the previous turn.")
                    break

                if raw.strip().lower().startswith("p"):
                    queried_total = parse_probability_query(raw)
                    exact_distribution_4_turns = compute_occurrence_distribution_horizon(
                        predictor=predictor,
                        turn_index=turn_index,
                        target_total=queried_total,
                        horizon=4,
                    )
                    at_least_once_by_horizon = compute_at_least_once_by_horizon(
                        predictor=predictor,
                        turn_index=turn_index,
                        target_total=queried_total,
                        max_horizon=4,
                    )
                    immediate_probability = probabilities[queried_total]
                    print_probability_query_results(
                        queried_total=queried_total,
                        immediate_probability=immediate_probability,
                        exact_distribution_4_turns=exact_distribution_4_turns,
                        at_least_once_by_horizon=at_least_once_by_horizon,
                    )
                    continue

                rolled_total = parse_roll_input(raw)
                if predictor.cards_left_for_total(rolled_total) <= 0:
                    print(
                        f"Total {rolled_total} is not available in the current deck state."
                        " Re-enter this turn's roll."
                    )
                    continue

                history.append((copy.deepcopy(predictor), turn_index, turns_taken))
                predictor.apply_observed_roll(rolled_total, player_index)
                turn_index += 1
                turns_taken += 1
                break
            except ValueError as exc:
                print(f"Invalid input: {exc}")


if __name__ == "__main__":
    main()
