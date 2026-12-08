Allow builders that cannot consume remote image URLs or data-URI images, especially the LaTeX and Texinfo builders, to include those images by materializing usable local image files during the build.

Leave builders that already support those URI forms unchanged. Detect the actual downloaded or decoded image type from its contents, update image nodes and candidates so normal asset copying works, preserve the original URL for diagnostics, and warn when a remote image cannot be fetched.

Forced rebuilds must retain downloaded bodies and use standard HTTP conditional requests when revalidating unchanged remote images, so unchanged assets are not downloaded again.
