# Decisions

- **Missing prices:** the row stays with a blank price and total, and is counted in `prices_unparseable`. Guessing a price would invent revenue, and using 0 would claim the goods were free. The cost is that revenue is understated until the owner fills them in.
- **Returns:** negative quantities stay, with `is_return` set to True. A return is a real event, so deleting it would overstate revenue and hide how much came back.
- **Duplicates:** same `order_id` and same values after cleaning, so a line retyped as " IKEJA " still counts as a copy. The first copy is kept.
- **Same `order_id`, different values:** both rows stay and the id is listed in `order_ids_to_review`. The tool cannot know which is right.
- **Bad dates:** these are rejected first, so a copied row with a bad date counts as rejected, not as a duplicate.
