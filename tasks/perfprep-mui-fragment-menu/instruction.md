Work in `/workspace/material-ui`.

Allow `Menu` and `MenuList` items to be rendered conditionally and nested inside React Fragments while preserving all existing behavior for initial focus, selected items, disabled items, text navigation, and arrow-key navigation. Non-item and grouped children must stay out of menu focus navigation without requiring applications to add `muiSkipListHighlight` markers merely for those compositions.

Add unit and integration coverage for the supported conditional and Fragment-nested compositions. Do not break existing `Menu`, `Select`, `Tabs`, or `Stepper` behavior. Keep the public API backward compatible.
