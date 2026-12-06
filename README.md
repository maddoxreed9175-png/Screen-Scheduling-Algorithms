# Screen Scheduling Algorithms

[uv](https://docs.astral.sh/uv/getting-started/installation/) is needed to set up all dependencies.

To install all needed dependencies:
```sh
uv sync
```

To run the main script:
```sh
uv run main.py
```

Visualization of results can be found in `visualize.ipynb`.

## Statistics
- Avg %: Average of the algorithm's revenue as a percent of the best revenue in each example.
- Worst %: The algorithm's lowest percent across all of the examples. If it's 100%, then it was optimal or tied for optimal in every example.
- Best %: The algorithm's highest percent across all of the examples. If it's 100%, then it was optimal or tied for optimal in at least one example. 
- Std dev: Standard deviation.
- Shortfall: Average percentage points below 100, of the examples where the algorithm was not optimal.
- Avg ms: Average running time per example in milliseconds.

## Six Required Questions

Q: What computational problem are you solving?
A: We are trying to find an algorithm to maximize the amount of revenue a movie theater can earn.

Q: What algorithm did you choose, and why?
A:

Q: What alternative approach did you reject, and why?
A:

Q: What is the theoretical time/space complexity?
A:

Q: Where did AI help -- and where did it fail or require supervision?
A:

Q: What happens when the input becomes 10x or 100x larger?
A:
