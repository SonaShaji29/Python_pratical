
import pandas as pd
import numpy as np


df = pd.read_excel("StudentPerformanceFactors.xlsx")


print("FIRST 10 STUDENT RECORDS")
print(df.head(10))


print("\nDATASET INFORMATION")
df.info()

print("\nMISSING VALUES")
print(df.isnull().sum())


for col in df.columns:
    if df[col].isnull().any():
        if pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(df[col].median())
        else:
            df[col] = df[col].fillna(df[col].mode()[0])

print("\nMISSING VALUES AFTER HANDLING")
print(df.isnull().sum())


print("\nEXAM SCORE STATISTICS")
print("Mean:", np.mean(df["Exam_Score"]))
print("Median:", np.median(df["Exam_Score"]))
print("Standard Deviation:", np.std(df["Exam_Score"]))

print("\nHOURS STUDIED")
print("Minimum:", np.min(df["Hours_Studied"]))
print("Maximum:", np.max(df["Hours_Studied"]))


count = np.sum(df["Exam_Score"] > 80)
print("\nStudents scoring above 80:", count)


df["Study_Efficiency"] = np.where(
    df["Hours_Studied"] > 0,
    df["Exam_Score"] / df["Hours_Studied"],
    0
)


df["Performance_Category"] = np.where(
    df["Exam_Score"] >= 80,
    "Excellent",
    np.where(
        df["Exam_Score"] >= 60,
        "Good",
        "Needs Improvement"
    )
)


print("\nUPDATED DATASET")
print(df.head(10))


print("\nPERFORMANCE CATEGORY COUNTS")
print(df["Performance_Category"].value_counts())


df.to_excel("Updated_Student_Performance.xlsx", index=False)

print("\nUpdated dataset saved successfully!")
