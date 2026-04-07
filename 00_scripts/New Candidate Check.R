candidates_themes <- read_csv('00_data/candidates list.csv')

# give me all the words that aren't in the candidates list
tst <- grouped_word_counts %>%
  anti_join(candidates_list 
            %>% filter(candidate == 1)
            )


# tst <- grouped_word_counts %>%
#   anti_join(candidates_list)
# 
# 
# tst <- grouped_word_counts %>%
#   semi_join(candidates_themes) %>%
#   left_join(word_variants) %>%
#   select(grouped_word, points_group, variants) %>%
#   write_csv('00_data/test.csv')


write_clip(tst)
# write_clip(word_counts)
