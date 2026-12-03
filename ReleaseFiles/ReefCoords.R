# written by Johanna Wren modified by Taylor Ely
# Load required libraries
library(sf)
library(dplyr)

# Set working directory
setwd("/home/tely/Documents/shpfile")

# Step 1: Read and clean the shapefile
testsf <- read_sf("WCMC008_CoralReef2018_Py_v4_1.shp")
testsf <- st_make_valid(testsf)
testsf <- st_cast(testsf, "MULTIPOLYGON")

# Constants
distance_interval <- 1000       # 1 km in meters
deg_to_meters <- 111320          # Rough conversion factor for degrees to meters

# Function to generate grid in lon/lat
generate_grid <- function(xmin, xmax, ymin, ymax) {
  avg_lat <- (ymin + ymax) / 2
  x_spacing <- distance_interval / (deg_to_meters * cos(avg_lat * pi / 180))
  y_spacing <- distance_interval / deg_to_meters
  
  x_seq <- seq(xmin, xmax, by = x_spacing)
  y_seq <- seq(ymin, ymax, by = y_spacing)
  
  grid_points <- expand.grid(x = x_seq, y = y_seq)
  st_as_sf(grid_points, coords = c("x", "y"), crs = 4326)
}

# Step 2: Create grid covering both longitude sections (crosses dateline)
grid1 <- generate_grid(125, 180, 0, 40)      # 125°E to 180°E
grid2 <- generate_grid(-180, -140, 0, 40)    # 180°W to 140°W
full_grid <- rbind(grid1, grid2)

# Step 3: Filter grid points inside coral reef polygons
points_within <- full_grid[lengths(st_within(full_grid, testsf)) > 0, ]

# Step 4: Extract coordinates and export to CSV
coords <- st_coordinates(points_within)
output_df <- data.frame(longitude = coords[, 1], latitude = coords[, 2])
write.csv(output_df, "coral_grid_points_1km_largerrange.csv", row.names = FALSE)
st_write(points_within, "coral_grid_points_1km_largerrange.kml", driver = "KML")

