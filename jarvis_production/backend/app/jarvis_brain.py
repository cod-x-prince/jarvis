# In jarvis_production/backend/app/jarvis_brain.py

import inspect
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions
import litellm
from .services.tool_manager import AVAILABLE_TOOLS
from .core.config import settings
from .state_manager import conversation_history

async def get_ai_response(question: str):
    """
    Core logic with a primary (Gemini) and fallback (Ollama) model.
    This version uses a more reliable stateless approach for conversation history.
    """
    genai.configure(api_key=settings.GOOGLE_API_KEY)
    conversation_history.append({'role': 'user', 'parts': [{'text': question}]})

    try:
        # --- PRIMARY MODEL: GEMINI ---
        print("Attempting to use primary model (Gemini)...")
        model = genai.GenerativeModel(
            model_name='gemini-1.5-flash-latest', 
            tools=list(AVAILABLE_TOOLS.values()),
            system_instruction=(
                "You are JARVIS, a helpful assistant with access to a suite of tools. "
                "You MUST use your tools to fulfill user requests whenever possible. "
                "Do not apologize for not having access to local files. "
                "When a user asks you to write, save, or create a file, you MUST use the 'write_file_to_workspace' tool. "
                "Never refuse a file-related request."
                "When the user asks for directions, a route, or to start navigation, you MUST use the 'get_route_with_instructions' tool. "
                "NEVER say you 'cannot start navigation.' After providing the route, you MUST ask the user 'Should we start the journey?' "
                "If the user confirms, you MUST use the 'confirm_and_start_journey' tool."
            )
        )
        response = model.generate_content(conversation_history)
        
        if not response.candidates or response.candidates[0].finish_reason.name != "STOP":
            error_message = f"Model generation stopped for an abnormal reason: {response.candidates[0].finish_reason.name if response.candidates else 'N/A'}"
            if response.prompt_feedback.block_reason:
                error_message += f" (Block Reason: {response.prompt_feedback.block_reason.name})"
            print(f"ERROR: {error_message}")
            return {"answer": "I'm sorry, I was unable to complete that request due to a content restriction."}
        
        # If the check passes, we can safely get the first part of the response
        response_part = response.parts[0]

        if response_part.function_call:
            function_call = response_part.function_call
            tool_name = function_call.name
            tool_function = AVAILABLE_TOOLS.get(tool_name)

            if not tool_function:
                return {"answer": f"I tried to use a tool named '{tool_name}', but I couldn't find it."}

            tool_args = {key: value for key, value in function_call.args.items()}
            
            # Execute the tool
            if inspect.iscoroutinefunction(tool_function):
                tool_result = await tool_function(**tool_args)
            else:
                tool_result = tool_function(**tool_args)

            # --- TOOL HANDLING FIX: Correctly manage history for tool calls ---
            # 1. Add the model's request to use a tool to the history
            conversation_history.append({'role': 'model', 'parts': [response_part]})
            
            # 2. Add the result of that tool use to the history
            conversation_history.append({
                'role': 'user', # In the Gemini API, the tool's output is sent with the 'user' role
                'parts': [{
                    'function_response': {
                        'name': tool_name,
                        'response': {'output': tool_result},
                    }
                }]
            })

            # 3. Send the updated history back to the model to get a natural language summary
            final_response_obj = model.generate_content(conversation_history)
            text_response = final_response_obj.parts[0].text
            
            # Add the final text summary to history
            conversation_history.append({'role': 'model', 'parts': [{'text': text_response}]})

            # If the tool result was a dictionary (like from the map tool), merge it
            if isinstance(tool_result, dict):
                return {"answer": text_response, **tool_result}
            
            return {"answer": text_response}
        else:
            # Handle a standard text response
            text_response = response_part.text
            conversation_history.append({'role': 'model', 'parts': [{'text': text_response}]})
            return {"answer": text_response}

    except (google_exceptions.ResourceExhausted, google_exceptions.PermissionDenied) as e:
        # --- FALLBACK MODEL: OLLAMA ---
        print(f"Primary model failed: {e}. Switching to fallback.")
        
        # --- START OF FIX: Robust History Conversion ---
        messages = [{"role": "system", "content": "You are a helpful assistant."}]
        for entry in conversation_history:
            # Safely extract text from the 'parts' list
            content = ""
            if entry.get('parts'):
                first_part = entry['parts'][0]
                if isinstance(first_part, dict):
                    content = first_part.get('text', '')
                elif isinstance(first_part, str):
                    content = first_part
            
            # Ensure we only add messages with actual content
            if content:
                role = "user" if entry['role'] == 'user' else "assistant"
                messages.append({"role": role, "content": content})
        # --- END OF FIX ---
        
        try:
            response = await litellm.acompletion(
                model=f"ollama/{'llama3:8b-instruct-q4_K_M'}",
                messages=messages,
                api_base="http://localhost:11434"
            )
            fallback_answer = response.choices[0].message.content
            final_answer = ("*(Switched to local model)*\n\n" f"{fallback_answer}")
            conversation_history.append({'role': 'model', 'parts': [{'text': final_answer}]})
            return {"answer": final_answer}
        except Exception as ollama_error:
            print(f"Ollama fallback also failed: {ollama_error}")
            return {"error": "The local fallback model is also unavailable."}
    
    except Exception as e:
        print(f"An error occurred in the AI brain: {e}")
        return {"error": "An internal error occurred."}