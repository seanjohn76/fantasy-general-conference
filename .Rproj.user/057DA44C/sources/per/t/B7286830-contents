word_variants <- word_counts %>%
  group_by(grouped_word) %>%
  arrange(
    desc(grouped_word_count),
    desc(count)
    ) %>%
  group_by(grouped_word) %>%
  arrange(desc(count)) %>%
  summarise(variants = paste(word, collapse = "|"), .groups = "drop") %>%
  mutate(
    variants = ifelse(nchar(variants) > 35, 
                             sub("\\|[^|]*$", "", substr(variants, 1, 35)), 
                             variants)
  ) 
  
  