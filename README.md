# predict-balanced-dice
Predictor for Balanced Dice on colonist.io

DISCLAIMER: This is not an offficial colonist.io repository

colonist.io has designed a balacned dice for the online game
The details of the same can be found here - https://blog.colonist.io/balanced-dice-designing/

The colinist.io team has uploaded the code for the balanced dice here - https://pastebin.com/wWH4Ka96?ref=colonist-blog
The same code has been duplicated in this repostory too for reference. 

The code currently supports the 4-player version: Annabeth, Bob, Charlie, Joker

HOW TO RUN?
*  Just run the python script: python3 colonist_dice_predictor.py
*  You will see the probability distributions for every number before every roll
*  For more details and features, refer to the sections below 

HOW TO USE?
*  Pick the starting player (so that the user can always be P4 i.e. Joker, A, B, C correspond to P1, P2, P3 respectively)
*  Enter dice rolls by simply entering the total, or space separated values of the two dice
*  Enter p<value> to get a probability analysis for the entered value

WHAT IS COVERED IN THE PROBABILITY ANALYSIS? 
*  Probability of rolling the number in the immmediate next roll
*  Porbability of the number being rolled 1, 2, 3, and 4 times in the next 4 rolls
*  Probability of the number being rolled at least once in the next 1, 2, 3, and 4 rolls

HOW IS THIS USEFUL? 
The balanced dice created by the colonist.io team ensures relatively better fit distributions. It also has certain rules created specifically for this kind of a game (for instance, the number of times a player has rolled a 7 is tracked and it affects the probability of that player rolling a 7, since rolling a 7 has a special effect in the game). Therefore, since the dice rolls are not similar to conventional dice rolls, a tracker like this can help strategise better with a better knowledge about probabilities.
