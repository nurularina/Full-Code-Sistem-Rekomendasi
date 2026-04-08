from recommender.llm.explanation import explain_recommendation

user_input = "Saya tertarik pada mata kuliah Artificial Intelligence dan Machine Learning"

recommendations = [
    "Deep Learning",
    "Natural Language Processing",
    "Computer Vision"
]

result = explain_recommendation(user_input, recommendations)

print("\n===== PENJELASAN SISTEM =====\n")
print(result)