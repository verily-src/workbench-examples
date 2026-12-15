# Verily Workbench Notebook Cost Estimator

This tool helps you estimate the approximate GCP cost of running your Jupyter notebooks on a Verily Workbench JupyterLab application. It provides cost breakdowns for compute, storage, and query expenses.

## Overview

The **Notebook Cost Estimator** is an interactive Jupyter notebook that estimates your notebook's operational costs by analyzing:

- **Compute resources**: VM machine type, region, disk size, and runtime duration
- **Storage costs**: Cloud Storage buckets and BigQuery dataset query/storage costs
- **Data transfer**: Associated egress and query processing charges

This tool helps you plan your workload costs before running expensive analyses or long-running jobs.

## Features

### 1. **Interactive Input Interface**
- Discover and select your Jupyter notebook files
- Specify runtime duration, data size, and query parameters
- Choose GCP regions and machine types

### 2. **Compute Cost Estimation**
Supports multiple GCP machine families:
- **N1**: General-purpose instances (supports GPU workloads)
- **N2**: Second-generation general-purpose (higher memory bandwidth)
- **E2**: Cost-optimized general-purpose instances
- **C2**: Compute-optimized for CPU-intensive workloads

Pricing based on current GCP rates (November 2025) for supported regions:
- `us-central1`, `us-east1`, `us-west1`
- `europe-west1`, `asia-southeast1`
- And other Workbench-supported regions

### 3. **Storage Cost Estimation**
Estimates costs for different resource types:
- **BigQuery Datasets/Tables**: Query-based pricing + storage costs
- **Cloud Storage Buckets**: Storage + data transfer pricing
- **Referenced Resources**: External data (no workspace storage cost)
- **Controlled Resources**: Managed within your workspace

### 4. **Workspace Resource Discovery**
Automatically discovers and analyzes your workspace data:
- Lists Cloud Storage buckets and their sizes
- Queries BigQuery dataset schemas and table sizes
- Provides detailed resource information via the Workbench CLI (`wb`)

### 5. **Cost Breakdown Display**
Generates a detailed cost summary table showing:
- Compute costs (by hour)
- Storage costs (Cloud Storage + BigQuery)
- Query processing costs (BigQuery)
- **Total estimated cost**

## Getting Started

### Prerequisites

- Access to a Verily Workbench workspace
- Verily Workbench CLI (`wb`) installed in your JupyterLab environment
- Python 3.9 or later
- Required Python packages: `pandas`, `ipywidgets`

### Running the Notebook

1. **Open the notebook** in your Verily Workbench JupyterLab environment:
   ```
   notebook_cost_estimator/cost_estimator.ipynb
   ```

2. **Run the entire notebook** (Kernel → Restart Kernel and Run All Cells)

3. **Provide your inputs** in the interactive widgets:
   - Select your notebook file
   - Specify estimated runtime (in hours)
   - Enter data size (in GB)
   - Indicate number and complexity of queries
   - Choose your GCP region and machine type

4. **Review the cost breakdown** displayed at the end of the notebook

5. **Discover workspace resources** (optional):
   - Use the workspace resource discovery section to analyze actual bucket and dataset sizes
   - Get detailed information about specific resources

## Pricing Information

The tool uses current GCP pricing as of November 2025. **Note:** Prices may change—please verify against current [GCP Pricing](https://cloud.google.com/pricing) and [Verily Workbench documentation](https://support.workbench.verily.com/docs/guides/cloud_apps/apps_intro/).

### Key Pricing Assumptions

- **Compute**: Hourly rates for selected machine type and region
- **Cloud Storage**: $0.04 per GB/month (Standard storage)
- **BigQuery Queries**: $6.25 per TB of data scanned
- **BigQuery Storage**: $0.02 per GB/month for active tables

For complete pricing details and regional variations, see:
- [GCP Compute Pricing](https://cloud.google.com/compute/all-pricing)
- [BigQuery Pricing](https://cloud.google.com/bigquery/pricing)
- [Cloud Storage Pricing](https://cloud.google.com/storage/pricing)

## Usage Examples

### Example 1: Estimate Cost for a Data Analysis Notebook
```
- Notebook: analysis.ipynb
- Runtime: 2 hours
- Data Size: 50 GB
- Queries: 3 BigQuery queries (~500 GB scanned total)
- Machine: n1-standard-4 (4 vCPU, 15 GB RAM)
- Region: us-central1

Expected Output:
- Compute: $0.38 (2 hours × $0.19/hour)
- Storage: ~$2.00
- Queries: ~$3.13 (500 GB × $6.25/TB)
- Total: ~$5.51
```

### Example 2: Long-Running Machine Learning Job
```
- Notebook: ml_training.ipynb
- Runtime: 24 hours
- Data Size: 500 GB
- Queries: 10 BigQuery queries (~5 TB scanned total)
- Machine: n1-highmem-4 (4 vCPU, 26 GB RAM)
- Region: us-central1

Expected Output:
- Compute: $5.68 (24 hours × $0.237/hour)
- Storage: ~$20.00
- Queries: ~$31.25 (5 TB × $6.25/TB)
- Total: ~$56.93
```

## Workspace Resource Discovery

The notebook includes a section to discover and analyze actual workspace resources using the `wb` CLI:

1. **List Cloud Storage buckets** and their sizes
2. **Query BigQuery datasets** for table counts and storage usage
3. **Get specific resource details** to inform your cost estimates

This helps you create more accurate estimates based on your actual workspace configuration.

## Troubleshooting

### "wb command not found"
- Ensure the Verily Workbench CLI is installed in your environment
- Check that your JupyterLab app has sufficient permissions to access `wb`

### "No notebooks found"
- Navigate to the directory containing your notebook before running this tool
- Ensure your notebook files have the `.ipynb` extension

### Pricing seems outdated
- Pricing reflects November 2025 rates
- For current pricing, check [GCP Pricing](https://cloud.google.com/pricing)
- Update pricing variables in Cell 8 (`storage_price_per_gb_month`, `bq_query_price_per_tb`, etc.)

### Cannot access workspace resources
- Verify you have appropriate IAM permissions for BigQuery and Cloud Storage
- Check that your workspace has connected GCP resources
- Ensure you're logged into the Workbench CLI (`wb auth login`)

## Important Disclaimers

⚠️ **This is an estimation tool** — actual costs may vary based on:
- Actual runtime duration and resource utilization
- Data transfer patterns and egress charges
- Unused storage periods and cleanup frequency
- Changes to GCP pricing
- Regional pricing variations
- Reserved capacity discounts or committed use discounts

Always review your actual GCP billing to compare with these estimates.

## Support

For more information:
- [Verily Workbench Documentation](https://support.workbench.verily.com/)
- [GCP Cloud Apps Guide](https://support.workbench.verily.com/docs/guides/cloud_apps/apps_intro/)
- [GCP Pricing Calculator](https://cloud.google.com/products/calculator)

## Related Examples

See also:
- [`notebook_cleaner.py`](./notebook_cleaner.py) - Clean up and optimize notebooks
- Other Workbench examples in the repository

## License

This tool is part of the Verily Workbench Examples repository. See the repository LICENSE file for details.
