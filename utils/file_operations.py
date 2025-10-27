import json
import pandas as pd

def save_parsed_data(data, format_type='json'):
    if format_type == 'json':
        return json.dumps(data, indent=4), 'application/json', 'parsed_resume.json'
    elif format_type == 'csv':
        # Flatten dictionary for CSV
        flat_data = {}
        for key, value in data.items():
            if isinstance(value, list):
                flat_data[key] = ", ".join(value)
            else:
                flat_data[key] = value
        df = pd.DataFrame([flat_data])
        return df.to_csv(index=False), 'text/csv', 'parsed_resume.csv'
    return None, None, None