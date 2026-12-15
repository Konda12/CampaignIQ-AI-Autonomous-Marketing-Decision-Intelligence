# Official SQLite adapter

`campaigniq.source_adapter` reads the public challenge SQLite files in read-only mode and joins case scopes, delivery records, ads, qualifying outcome reports, secondary metric reports, and ad limits. It applies the request `as_of` cutoff to delivery dates and report publication/settlement dates. Funding is fail-closed: a candidate needs an eligible scope, settled qualifying outcomes, a confirmed secondary metric that passes the request limit, and a positive cap. The CI integration test checks the Starbucks worked sample before running all 500 scored requests.

The current adapter intentionally leaves creative recommendations and completed/proposed A/B reasoning empty; those are separate unfinished evaluation dimensions. A structurally valid output is not proof of full leaderboard-level correctness.
