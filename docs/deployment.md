# Deployment Practices

## CI/CD Pipeline
Every push runs the test suite, linter, and security scan. Merges to main deploy automatically to staging; production releases are promoted from staging with a single click. Deployments use a blue-green strategy: the new version (green) receives 100% of traffic only after health checks pass on the staging soak.

## Rollback & Feature Flags
Rollback is a redeploy of the previous green container and completes in under two minutes. Risky features ship behind feature flags so they can be disabled without a deploy. Flags are evaluated per-tenant and must have a kill switch documented in the runbook.

## Canary Releases
Enterprise-tier customers can opt into canary releases, where 5% of traffic receives the new version for 48 hours before full rollout. Error-rate budgets gate promotion: if the canary error rate exceeds the baseline by 0.5%, the rollout halts automatically.