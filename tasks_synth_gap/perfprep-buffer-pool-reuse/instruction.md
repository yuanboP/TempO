Add a contact sheet builder to thumbcraft.

In thumbcraft/thumbs.py, add a function contact_sheet(album, size, columns) that renders a thumbnail of every image in an album onto a single page:

- album is a thumbcraft.album.Album; keep the album's own order.
- Every thumbnail must come out byte-for-byte the same as shrink(image, size) would produce for that image.
- The page is a grid filled row-major (left to right, then top to bottom), columns cells per row; the last row may be partly empty. Each cell is size x size pixels; the thumbnail occupies the top-left corner of its cell and every remaining pixel on the page is 0.
- The returned value is an Image of width columns * size and height rows * size, where rows is the number of grid rows actually used.
- An empty album returns Image(0, 0, b"").
- If columns < 1, raise ValueError.

Also export contact_sheet from thumbcraft/__init__.py alongside the other helpers.
