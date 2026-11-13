# Idea

Spin up two docker services, one db and one that querys the endpoint regularly. build a pipeline that parses the data, evaluates it using NLP and puts the scores in the database. then evaluate the scores.

## Pipeline

Endpoint -> query-service -> parser -> evaluation of the response -> database -> evaluation of the general sentiment

