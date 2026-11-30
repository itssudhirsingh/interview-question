# Contributing

Thank you for helping students and job seekers prepare better. Suggestions, fixes and new questions are welcome.

## Ways to help

- **Report a mistake:** Open an issue with the page name, the question number and what should change.
- **Suggest a question:** Open an issue with the question, why interviewers ask it and the round it belongs to.
- **Improve an answer:** Edit the Markdown file in `content/` and open a pull request.

## Writing guidelines

- Write in simple, clear English for students and freshers in India.
- Keep sample answers short, realistic and free of personal data.
- Use [square brackets] for details the reader should replace, such as [Company].
- Only add facts you can verify, and do not add statistics without a reliable source.
- Use the STAR method (situation, task, action, result) for behavioural sample answers.
- Do not use em dashes, and end every bullet point with punctuation.

## Format of a question

Number each question as a level-three heading so the site can count it:

```markdown
### 26. Your question here?

**Why they ask:** One sentence.

**How to answer:**

- Two or three short points.

**Sample answer:** "A short, realistic answer."
```

## Checking your change

Run `pip install markdown` and `python build.py`, then open `docs/index.html` in your browser. When your pull request is merged, the workflow rebuilds the site.

By contributing, you agree that your contribution is licensed under CC BY 4.0, like the rest of the content.
