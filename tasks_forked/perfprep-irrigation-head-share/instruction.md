## Head share on the delivery sheet

The ditch riders read the sheet at the gate and keep having to phone the office
to ask how much of the head gate actually reaches the ditch they are standing
at. Put that number on the sheet.

`render_sheet` should append the channel's head share to every line, so a line
that reads

    LAT-A1 120 via HEAD>MAIN-A>LAT-A1

becomes

    LAT-A1 120 via HEAD>MAIN-A>LAT-A1 head=30%

The head share is the same percentage the audit notices already quote, rendered
as a whole number followed by a percent sign. Every line of the sheet gets the
suffix, in the same order the rows already come out in. Nothing else about the
sheet changes.
