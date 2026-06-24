'''
This script is used to check the file existence of a given file path returned by the LLM.
'''
import json
import os
import fnmatch
import requests

# Target URLs without query parameters.
dev_url ="https://dev.sidereus-ai.com/api/file/list"
url = "https://sidereus-ai.com/api/file/list"


# Request headers.
headers = {
    "accept": "*/*",
    "accept-language": "en",
    "authorization": os.getenv("SIDEREUS_AUTHORIZATION", ""),
    "content-type": "application/json",
    # Referer is often required by server-side request validation.
    "referrer": dev_url,
    # Browser-like User-Agent to reduce server-side request rejection.
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
def check_file_existence(taskID, file_path: str) -> bool:
    '''
    Check if the file exists at the given file path.
    Supports both relative workspace paths and absolute server paths.
    If input is file: success if exists and size > 0.
    If input is directory: success if exists and contains at least one file with size > 0.
    '''
    # Normalize path to handle ./ and extra slashes
    file_path = os.path.normpath(file_path)
    
    # Identify path type and construct task-relative path
    if file_path.startswith('/'):
        # Absolute server path handling
        segments = file_path.split(os.sep)
        try:
            # Find the segment that matches taskID to determine the relative part
            task_idx = segments.index(str(taskID))
            task_relative_path = os.sep.join(segments[task_idx:])
        except ValueError:
            # If taskID not in segments, it might be a different structure or 
            # the absolute path doesn't contain the taskID. 
            # We'll try to use the path as is but it's risky for the API.
            print(f"Warning: taskID {taskID} not found in absolute path {file_path}")
            task_relative_path = file_path
    else:
        # Workspace relative path handling
        task_relative_path = os.path.join(str(taskID), file_path)

    # Determine parent directory to search in and the target name
    query_path = os.path.dirname(task_relative_path)
    base_name = os.path.basename(task_relative_path)
    
    # Params for first request
    params = {
        "path": query_path
    }

    try:
        # 1. Check if the target exists in its parent directory
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code != 200:
            print(f"Request failed, status code: {response.status_code}")
            print(response.text)
            return False
            
        resp = response.json()
        if not resp.get('success'):
            print(f"API Error: {resp}")
            return False
            
        files = resp.get('files', [])
        
        # Check if base_name is a pattern
        is_pattern = '*' in base_name or '?' in base_name
        
        target_items = []
        if is_pattern:
            for f in files:
                if fnmatch.fnmatch(f['name'], base_name):
                    target_items.append(f)
        else:
            for f in files:
                if f['name'] == base_name:
                    target_items.append(f)
                    break
        
        if not target_items:
            print(f"Target '{file_path}' not found in '{query_path}'.")
            return False
            
        # 2. Apply logic based on type (return True if ANY matching item passes)
        for target_item in target_items:
            # Full task-relative path for the current matching item
            current_task_rel_path = os.path.join(query_path, target_item['name'])
            
            if target_item['type'] == 'directory':
                print(f"Target '{current_task_rel_path}' is a directory. Checking contents...")
                
                # Construct path to query directory contents
                params_dir = {"path": current_task_rel_path}
                
                resp_dir = requests.get(url, headers=headers, params=params_dir)
                
                if resp_dir.status_code != 200:
                    continue
                    
                data_dir = resp_dir.json()
                if not data_dir.get('success'):
                    continue
                    
                files_in_dir = data_dir.get('files', [])
                
                for f in files_in_dir:
                    if f['type'] != 'directory':
                        try:
                            size = int(f['size'])
                            if size > 0:
                                print(f"  Found valid file: {f['name']} (size: {size})")
                                print(f"Directory '{current_task_rel_path}' check PASSED.")
                                return True
                        except (ValueError, TypeError):
                            continue
            else:
                # It is a file
                try:
                    size = int(target_item['size'])
                    if size > 0:
                        print(f"File '{current_task_rel_path}' check PASSED (size: {size}).")
                        return True
                except (ValueError, TypeError):
                     continue
        
        print(f"Target '{file_path}' check FAILED (no valid files/directories found).")
        return False

    except Exception as e:
        print(f"An error occurred: {e}")
        return False

if __name__ == "__main__":
    # Test case 1: Relative path (File)
    test_case1=("9143", "AF-P24941-F1-model_v6.pdb")
    # Test case 2: Relative path (Directory)
    test_case2=("9143", "build")
    # Test case 3: Relative path with pattern
    test_case3=("9178", "./build/input_*")

    print("--- Running Test Case 1 ---")
    check_file_existence(test_case1[0], test_case1[1])
    print("\n--- Running Test Case 2 ---")
    check_file_existence(test_case2[0], test_case2[1])
    print("\n--- Running Test Case 3 ---")
    check_file_existence(test_case3[0], test_case3[1])
