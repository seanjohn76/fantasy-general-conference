# Load the libraries
library(tidyverse)
library(rvest)
library(dplyr)
library(stringr)
library(stopwords)
library(textstem)
library(clipr)
library(openxlsx)


# Define the range of years
years <- 2023:2025  # Adjust this to whatever range of years you'd like

# Define the months (10 = October, 04 = April)
months <- c("10", "04")

# Generate the URLs dynamically
urls <- sapply(years, function(year) {
  sapply(months, function(month) {
    paste0("https://www.churchofjesuschrist.org/study/general-conference/", year, "/", month)
  })
})

# Initialize lists to store full texts and titles
all_full_texts <- list()
all_titles <- c()

# Loop through each URL to extract talk links and texts
for (url in urls) {
  # Read the HTML from the conference page
  webpage <- read_html(url)
  
  # Extract all anchor tags that link to the talks
  talk_links <- webpage %>%
    html_nodes("a") %>%
    html_attr("href") %>%
    na.omit() %>%
    unique() %>%
    .[grepl("^/study/general-conference/", .)] %>%  # Keep only talk links
    .[!grepl("session", .)]  # Exclude session links
  
  # Convert relative links to absolute links
  talk_links <- paste0("https://www.churchofjesuschrist.org", talk_links)
  
  # Loop through each talk link to fetch the full text
  full_texts <- vector("list", length(talk_links))
  
  for (i in seq_along(talk_links)) {
    # Read the HTML for each talk
    talk_page <- read_html(talk_links[i])
    
    # Extract the full text of the talk
    full_text <- talk_page %>%
      html_nodes('div.body-block') %>%  # Use the correct class to extract the text
      html_text(trim = TRUE)  # Trim whitespace from the text
    
    # Store the full text in the list
    full_texts[[i]] <- full_text
  }
  
  # Combine titles and full texts into a data frame for this URL
  talks_df <- data.frame(title = basename(talk_links), full_text = sapply(full_texts, paste, collapse = "\n"), stringsAsFactors = FALSE) %>%
    mutate(full_text = str_replace_all(full_text, '\\n+', ' ') %>% 
             str_replace_all('\\s+', ' '))
  
  # Append titles and full texts to the overall lists
  all_full_texts <- c(all_full_texts, talks_df$full_text)
  all_titles <- c(all_titles, talks_df$title)
}

# Create a combined data frame for all talks from both URLs
combined_talks_df <- data.frame(
  title = unlist(all_titles),
  full_text = unlist(all_full_texts)
) %>%
  filter(full_text != "")

# View the combined data frame
print(combined_talks_df)

# Get the list of stop words in English
stop_words <- stopwords::stopwords("en")

# Combine all full texts into a single string
combined_text <- paste(combined_talks_df$full_text, collapse = " ")

# Clean the combined text: remove punctuation and convert to lowercase
cleaned_text <- combined_text %>%
  str_replace_all("[[:punct:]]", " ") %>%  # Remove punctuation 
  str_replace_all("[^a-zA-Z]", " ") %>% # Remove numbers and symbols
  str_to_lower() 

# Split the cleaned text into words
words <- unlist(str_split(cleaned_text, "\\s+"))  # Split by whitespace

# Remove stop words
words <- words[!words %in% stop_words]

print(words)

# load pre-defined word groups
word_groups <- read_csv('00_data/word groups.csv')

# Create a data frame with word counts
word_counts <- data.frame(table(words)) %>%
  rename(word = words, count = Freq) %>%
  mutate(word = as.character(word)) %>%
  mutate(stem_word = lemmatize_words(word)) %>%
  left_join(word_groups) %>%
  mutate(grouped_word = ifelse(is.na(grouped_word), stem_word, grouped_word)) %>%
  group_by(stem_word) %>%
  mutate(stem_word_count = sum(count, na.rm = T)) %>%
  group_by(grouped_word) %>%
  mutate(grouped_word_count = sum(count, na.rm = T)) %>%
  filter(
    # grouped_word_count >= 5,
    nchar(grouped_word) > 2
    ) %>%
  ungroup()

write_clip(words)
glimpse(word_counts)

talks_count = nrow(combined_talks_df)

grouped_word_counts <- word_counts %>%
  distinct(
    grouped_word,
    grouped_word_count
  ) %>%
  arrange(desc(grouped_word_count)) %>%
  mutate(count_per_talk = grouped_word_count / talks_count) %>%
  mutate(group_size = case_when(
    count_per_talk >= 4 ~ '4 per talk',
    count_per_talk >= 3  ~ '3 per talk',
    count_per_talk >= 1.9  ~ '1.9 per talk',
    count_per_talk >= 1.2 ~ '1.2 per talk',
    count_per_talk >= 0.75 ~ '0.75 per talk',
    count_per_talk >= 0.5 ~ '0.5 per talk',
    count_per_talk >= 0.3 ~ '0.3 per talk',
    count_per_talk >= 0.15 ~ '0.15 per talk',
    T ~ 'remove'
  )) %>%
  mutate(points_group = case_when(
    count_per_talk >= 4 ~ 10,
    count_per_talk >= 3  ~ 15,
    count_per_talk >= 1.9  ~ 20,
    count_per_talk >= 1.2 ~ 35,
    count_per_talk >= 0.75 ~ 55,
    count_per_talk >= 0.5 ~ 80,
    count_per_talk >= 0.3 ~ 150,
    count_per_talk >= 0.15 ~ 250,
    T ~ 0
  )) %>%
  filter(group_size != 'remove')

# load pre-defined word groups
candidates_list <- read_csv('00_data/candidates list.csv')

candidate_words <- grouped_word_counts %>%
  semi_join(candidates_list %>% filter(candidate == 1))


word_variants <- word_counts %>%
  mutate(word = ifelse(is.na(word), stem_word, word)) %>%
  group_by(grouped_word) %>%
  arrange(
    desc(grouped_word_count),
    desc(count)
  ) %>%
  group_by(grouped_word) %>%
  arrange(desc(count)) %>%
  summarise(variants = paste(word, collapse = "|"), .groups = "drop") %>%
  mutate(
    variants = ifelse(nchar(variants) > 50, 
                      sub("\\|[^|]*$", "", substr(variants, 1, 50)), 
                      variants)
  ) 

theme_groups <- read_csv('00_data/theme groups.csv')

candidate_words <- candidate_words %>%
  left_join(word_variants) %>%
  left_join(theme_groups) %>%
  mutate(theme_group = ifelse(is.na(theme_group),
                              sample(c("wildcard1", "wildcard2", "wildcard3", "wildcard4", "wildcard5"), 
                                     sum(is.na(theme_group)), 
                                     replace = TRUE),
                              theme_group)) 


##################
write_clip(word_counts)
write_clip(candidate_words)
