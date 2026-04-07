# Load the existing workbook
wb <- loadWorkbook('Fantasy General Conference.xlsx')

# Remove the "Data" sheet if it exists
if ("Data" %in% names(wb)) {
  removeWorksheet(wb, "Data")
}

# Add a new "Data" worksheet
addWorksheet(wb, "Data")

# Generate random groups
random_groups <- candidate_words %>%
  distinct(theme_group) %>%
  filter(!str_detect(theme_group, 'wildcard')) %>%
  pull(theme_group) %>%
  sample(size = 3, replace = FALSE) %>%
  as.data.frame() %>%
  rename(theme_group = 1)  # Rename the column for clarity


# Generate random wildcards
random_wildcards <- candidate_words %>%
  distinct(theme_group) %>%
  filter(str_detect(theme_group, 'wildcard')) %>%
  pull(theme_group) %>%
  sample(size = 3, replace = FALSE) %>%
  as.data.frame() %>%
  rename(theme_group = 1)  # Rename the column for clarity

# Generate random words
random_words <- candidate_words %>%
  filter(theme_group %in% c(random_groups$theme_group, random_wildcards$theme_group)) %>%
  group_by(theme_group) %>%
  slice_sample(n = 8, replace = FALSE) %>%  # Sample 8 words per group
  arrange(theme_group, points_group) %>%
  mutate(lookup = paste(theme_group,row_number(), sep = ''))
  

# List of data tables to write to the Data sheet
data_list <- list(
  RandomWords = random_words, 
  RandomGroups = random_groups, 
  RandomWildcards = random_wildcards
)

# Write each data frame to different positions on the same sheet
start_row <- 1  # Track the starting row

for (name in names(data_list)) {
  writeDataTable(wb, sheet = "Data", x = data_list[[name]], 
                 startRow = start_row, tableName = name)
  
  # Increment starting row to avoid overlapping tables
  start_row <- start_row + nrow(data_list[[name]]) + 2  # Add space between tables
}

# Save the workbook, overwriting the existing file
saveWorkbook(wb, "Fantasy General Conference.xlsx", overwrite = TRUE)
