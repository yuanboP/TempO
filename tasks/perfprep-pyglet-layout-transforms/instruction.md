Extend pyglet's text layout API with constructor transforms and positioned bounds.

Allow `TextLayout`, `ScrollableTextLayout`, and `IncrementalTextLayout` to accept `x`, `y`, `z`, `anchor_x`, `anchor_y`, and `rotation` as constructor keyword arguments. Their defaults and behavior must match the existing properties. Keep `DocumentLabel`, `Label`, and `HTMLLabel` forwarding these values correctly.

Add read-only `left`, `right`, `bottom`, and `top` properties to text layouts. These properties must report the positioned and anchored bounds. Use an explicitly supplied width or height when present, and otherwise use the layout's content width or content height.

Preserve existing public behavior. Add focused tests covering constructor values, later property changes, and bounds for `TextLayout`, `ScrollableTextLayout`, `IncrementalTextLayout`, `DocumentLabel`, `Label`, and `HTMLLabel`.
