import requests
import os

def test_upload():
    url = 'http://127.0.0.1:5000/upload'
    
    files = [
        ('files', open('sample_marks.csv', 'rb')),
        ('files', open('sample_attendance.csv', 'rb')),
        ('files', open('sample_assignment.csv', 'rb'))
    ]
    
    try:
        response = requests.post(url, files=files)
        print(f"Status Code: {response.status_code}")
        print("Response Content:")
        print(response.json())
        
        if response.status_code == 200:
            print("\nPipeline test PASSED!")
        else:
            print("\nPipeline test FAILED!")
            
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        for name, f in files:
            f.close()

if __name__ == "__main__":
    test_upload()
