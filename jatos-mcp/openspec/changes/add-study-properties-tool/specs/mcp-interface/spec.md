## ADDED Requirements

### Requirement: The settings of one study and its batches are readable without a download

A read-only tool `get_jatos_study_properties` SHALL report, for one study named by id or uuid, its id, uuid,
title, locked and active state, `endRedirectUrl` and `studyInput`, and for each batch its id, title, active
state, `batchInput`, `maxTotalWorkers` and whether each of the five worker types is enabled. Values SHALL be
returned as the server gave them. The tool SHALL send only a GET for that one study, SHALL NOT request the
account-wide study list, and SHALL NOT request a study code.

#### Scenario: Settings are returned unaltered

- **WHEN** the study has `endRedirectUrl` `https://www.example.org/done?x=1` and a batch has a nested `batchInput`
- **THEN** both SHALL be returned exactly as the server gave them

#### Scenario: One request for one study

- **WHEN** the tool is called with a study id or uuid
- **THEN** exactly one request SHALL be sent, a GET whose path names that study

#### Scenario: Account data is not passed on

- **WHEN** the server's response includes `members`
- **THEN** the tool's result SHALL NOT contain them

#### Scenario: A field the server did not send is named

- **WHEN** a batch in the response has no `batchInput` key
- **THEN** the result SHALL list that field as missing, distinct from a `batchInput` whose value is null

#### Scenario: An unusable study reference is refused before any request

- **WHEN** the study reference is empty or contains characters other than letters, digits and hyphens
- **THEN** the tool SHALL return an error and SHALL send no request
