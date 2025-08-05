# Sentiment Analysis Project

A simple sentiment analysis tool that analyzes Persian text to determine the overall sentiment (positive, negative, or neutral) of a given paragraph.

## Features
- Analyzes Persian text for sentiment
- Identifies positive and negative sentences
- Provides an overall sentiment analysis
- Simple command-line interface

## Requirements
- Python 3.x
- No external dependencies required

## Usage
1. Run the script:
   ```
   python sentiment_analysis.py
   ```
2. Enter a paragraph in Persian when prompted
3. View the analysis results

## How It Works
The script uses a simple word-matching approach:
- Positive words: عالی, زیبا, خوشحال, شاد, بهتر
- Negative words: بد, غمگین, زشت, ناراحت, عصبی

Sentences are analyzed based on the presence of these words, and an overall sentiment is determined by comparing the number of positive and negative sentences.
