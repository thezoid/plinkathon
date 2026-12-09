Drop .css files in this folder and pick one under Look > Theme file in the dashboard.

A theme loads after the colors set in the dashboard, so anything here wins.
Override the CSS variables listed at the top of plinkathon/static/overlay.css
(the canvas board reads them too), or restyle the stable class names:
.stage .board .feed .feedItem .feedChip .feedText .feedResult

These files are served to the overlay at /themes/<name>.css.
