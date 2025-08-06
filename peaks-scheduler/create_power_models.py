import requests
import numpy as np
from scipy.optimize import curve_fit
import json
import sys
import os

# Function to model power consumption (exponential model)
def power_model(x, k0, k1, k2):
    return k0 + k1 * np.exp(k2 * x)

# Get node names from Kubernetes
def get_node_names():
    import subprocess
    result = subprocess.run(['kubectl', 'get', 'nodes', '-o', 'jsonpath={.items[*].metadata.name}'], 
                           capture_output=True, text=True)
    return result.stdout.strip().split()

# Query Prometheus for CPU utilization and power data
def get_metrics_data(node_name, prometheus_url):
    # Query for CPU utilization (last 24 hours with 5-minute intervals)
    cpu_query = f'avg_over_time(node_cpu_usage_seconds_total{{instance="{node_name}"}}[5m])[24h:5m]'
    cpu_response = requests.get(f'{prometheus_url}/api/v1/query', params={'query': cpu_query})
    
    # Query for power consumption from Kepler (last 24 hours with 5-minute intervals)
    power_query = f'avg_over_time(kepler_node_package_joules_total{{instance="{node_name}"}}[5m])[24h:5m]'
    power_response = requests.get(f'{prometheus_url}/api/v1/query', params={'query': power_query})
    
    if cpu_response.status_code != 200 or power_response.status_code != 200:
        print(f"Error fetching metrics for {node_name}")
        return None, None
    
    cpu_data = cpu_response.json()['data']['result']
    power_data = power_response.json()['data']['result']
    
    if not cpu_data or not power_data:
        print(f"No metrics data available for {node_name}")
        return None, None
    
    # Extract values
    cpu_values = [float(point[1]) for point in cpu_data[0]['values']]
    power_values = [float(point[1]) for point in power_data[0]['values']]
    
    # Normalize CPU utilization to 0-1 range
    max_cpu = max(cpu_values)
    cpu_normalized = [cpu/max_cpu for cpu in cpu_values]
    
    return cpu_normalized, power_values

# Create power model for a node
def create_node_power_model(node_name, prometheus_url):
    cpu_util, power = get_metrics_data(node_name, prometheus_url)
    
    if cpu_util is None or power is None:
        # Use default model parameters if data is not available
        return {"k0": 50.0, "k1": 30.0, "k2": 2.5}
    
    # Fit the model
    try:
        params, _ = curve_fit(power_model, cpu_util, power, p0=[50, 30, 2.5])
        return {"k0": float(params[0]), "k1": float(params[1]), "k2": float(params[2])}
    except:
        print(f"Error fitting model for {node_name}, using default parameters")
        return {"k0": 50.0, "k1": 30.0, "k2": 2.5}

def main():
    if len(sys.argv) < 2:
        
        prometheus_url = "http://prometheus-service.monitoring:9090"
    else:
        prometheus_url = sys.argv[1]
    
    nodes = get_node_names()
    models = {}
    
    for node in nodes:
        print(f"Creating power model for node {node}")
        models[node] = create_node_power_model(node, prometheus_url)
    
    # Save models to file
    with open('power_models.json', 'w') as f:
        json.dump(models, f, indent=2)
    
    print(f"Power models saved to power_models.json")

if __name__ == "__main__":
    main()
