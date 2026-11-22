Add real contacts to the CSV  
And add schedule configuration to the YAML file  
Then Github actions will run on a schedule  
(test first)

Right now, this script politely sends 2 emails per run  
Increase that later

We should send from 8am PT to 4pm ET  
And Monday to Friday  
This is 12 emails per day and ~50 per week

```yaml
on:
  schedule:
    - cron: '0 8-13 * * 1-5'
      timezone: 'America/Los_Angeles'

  workflow_dispatch:
```
