Add a join-order chooser to quarry/planner.py: a function
choose_join_order(store, candidates), where candidates is a list of
(left_table, left_column, right_table, right_column) tuples such as
join_candidates produces. Rank each candidate by the number of distinct values
its join column has on whichever side has fewer, and return a new list with the
candidates in ascending order of that rank. Candidates that tie keep their
original relative order. An empty candidate list returns an empty list. Naming
a table or column that is not loaded raises KeyError. The input list must not
be modified, and existing functions must keep working unchanged.
