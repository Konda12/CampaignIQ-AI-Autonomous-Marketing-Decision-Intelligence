# Source adapter implementation notes

The official source schema is captured in the CI job log before implementing joins. The adapter must join requests to scopes by case_id, deliveries by scope_id, ads by ad_id, and outcome/secondary/A-B/video evidence by delivery_id. All report visibility must be evaluated against the request as_of date and the report settlement date. Exact event, stage, metric and limit semantics must be taken from representative rows and campaign briefs, not guessed.
