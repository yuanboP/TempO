## Put each segment's peak draw on its rendered line

`orchard.render.render_plan` turns a pulse plan into one text line per segment:

    header root staged x5
      branch root.0 staged x3
        branch root.0.0 staged x2
          lateral root.0.0.0 single

Each line should now carry that segment's **peak draw** — the litres per minute
pulled by the segment together with everything hanging below it — in square
brackets, to one decimal place, sitting between the segment's key and its
staging tail:

    header root [1873.4 L/min] staged x5
      branch root.0 [936.1 L/min] staged x3
        branch root.0.0 [468.7 L/min] staged x2
          lateral root.0.0.0 [7.2 L/min] single

Rules:

* The figure is the same quantity `orchard.hydraulics` already reports for that
  node — a lateral with no children shows only its own emitters, a branch shows
  itself plus its whole subtree.
* One decimal place always, including trailing zeros (`[7.0 L/min]`).
* Indentation, the `kind key` label and the `single` / `staged xN` tail must
  come out exactly as they do today.
* `render_text` keeps joining the same lines with newlines.
