import os
import requests
import pandas as pd




class ETLTools:
    def __init__(self):
        pass


    def extract_load(self,url:str, output_folder:str, format:str):
        """" 
        this tool extract the data from the API url and loads it into the 
        desired location destination

        Arg:
            url(str): The API endpoint form which to extract data
            output_folder(str): the folder where the extract data will be saved

        return:
            str: a message indicating the success or failure of the operation

        """

        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        output_folder = os.path.join(project_root, output_folder)


        try:
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()

            filename = os.path.join(output_folder, f"extracted_data.{format}")
            os.makedirs(output_folder, exist_ok=True)

            df = pd.json_normalize(data["results"])
            if format == "csv":
                df.to_csv(filename, index=False)
            elif format == "json":
                df.to_json(filename, orient="records", lines=True)
            elif format == "parquet":
                df.to_parquet(filename, index=False)
            else:
                return f"Unsupported file format: {filename}"

            return f"Data successfully extracted and saved to {filename}"
        except requests.exceptions.RequestException as e:
            return f"Failed to extract data: {e}"



    def transform_load_context(self, file_path:str):

        """
        this tool transfors the data form the specified file and loads it into the desired 
        location (output_folder).

        Args:
            file_path(str): the path to the file containing the data to be transformed
            output_folder(str): the folder where the transformed data will be saved

        """
    
        file_extension = os.path.splitext(file_path)[1].lower()

        if file_extension == ".csv":
            df = pd.read_csv(file_path)
        elif file_extension == ".json":
            df = pd.read_json(file_path, lines=True)
        elif file_extension == ".parquet":
            df = pd.read_parquet(file_path)
        else:
            return f"Unsupported file format: {file_extension}"

        top_3_rows = str(df.head(3))

        return top_3_rows

    def execute_code(self, code:str):
        """
        thhis tool executes the provided code and returns the output 

        Args:
            code (str): the code to be executed 

        Return:
            str: the output of the executed code or an error message if execution fails
        """

        try:
            exec(code)
            return "code executed succesfully"
        except Exception as e:
            return f"Failed to execute code: {e}"

if __name__ == "__main__":
    obj = ETLTools()
    # print(obj.extract_load("https://pokeapi.co/api/v2/pokemon", "data/extract", "csv"))

    path = "D:\\Data-Agent\\data\\extract\\extracted_data.csv"
    print(obj.transform_load_context(path))