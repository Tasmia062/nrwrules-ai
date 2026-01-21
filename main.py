# # import os
# # from fastapi import FastAPI
# # from fastapi.responses import StreamingResponse
# # from openai import AsyncAzureOpenAI # Note the 'Async' import
# # from dotenv import load_dotenv
# # load_dotenv()


# # app = FastAPI()

# # # Configuration
# # endpoint = "https://mamabot-resource.cognitiveservices.azure.com/"
# # deployment = "gpt-4o-mini"
# # subscription_key = os.getenv("AZURE_OPENAI_API_KEY")  # Ideally, load this from os.environ
# # api_version = "2024-12-01-preview"

# # # Initialize Async Client
# # client = AsyncAzureOpenAI(
# #     api_version=api_version,
# #     azure_endpoint=endpoint,
# #     api_key=subscription_key,
# # )

# # async def generate_response_stream():
# #     """
# #     Generator function that yields chunks of data as they arrive.
# #     """
# #     response = await client.chat.completions.create(
# #         model=deployment,
# #         messages=[
# #             {"role": "system", "content": "You are a helpful assistant."},
# #             {"role": "user", "content": "I am going to Paris, what should I see?"}
# #         ],
# #         max_tokens=4096,
# #         temperature=1.0,
# #         top_p=1.0,
# #         stream=True
# #     )

# #     # Async iteration over the stream
# #     async for update in response:
# #         if update.choices:
# #             content = update.choices[0].delta.content
# #             if content:
# #                 print(content)  # For debugging
# #                 yield content

# # @app.get("/stream")
# # async def stream_openai():
# #     # Pass the generator to StreamingResponse
# #     return StreamingResponse(generate_response_stream(), media_type="text/plain")


# import os
# import time
# from fastapi import FastAPI
# from fastapi.responses import StreamingResponse
# from openai import AsyncAzureOpenAI
# from dotenv import load_dotenv

# load_dotenv()

# app = FastAPI()

# # Configuration
# endpoint = "https://mamabot-resource.cognitiveservices.azure.com/"
# deployment = "gpt-4o-mini"
# subscription_key = os.getenv("AZURE_OPENAI_API_KEY") 
# api_version = "2024-12-01-preview"

# client = AsyncAzureOpenAI(
#     api_version=api_version,
#     azure_endpoint=endpoint,
#     api_key=subscription_key,
# )

# async def generate_response_stream():
#     # 1. Start the stopwatch
#     start_time = time.perf_counter()
#     first_token_sent = False

#     response = await client.chat.completions.create(
#         model=deployment,
#         messages=[
#             {"role": "system", "content": "You are a helpful assistant."},
#             {"role": "user", "content": "I am going to Paris, what should I see?"}
#         ],
#         max_tokens=4096,
#         temperature=1.0,
#         top_p=1.0,
#         stream=True
#     )

#     async for update in response:
#         if update.choices:
#             content = update.choices[0].delta.content
#             if content:
#                 # 2. Check if this is the very first token content
#                 if not first_token_sent:
#                     ttft = time.perf_counter() - start_time
#                     print(f"\n--- TTFT: {ttft:.4f} seconds ---\n")
#                     first_token_sent = True
                
#                 yield content
#     print("\n--- Response complete ---\n", time.perf_counter() - start_time)

# @app.get("/stream")
# async def stream_openai():
#     return StreamingResponse(generate_response_stream(), media_type="text/plain")