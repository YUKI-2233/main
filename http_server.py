# Import required modules
import socket  # For network communication
import network  # For WiFi connection
import time, os  # For time operations and system functions

# Function to generate HTML page
def generate_html_content():
    """Generate HTML page containing available images"""
    # Get available image list
    available_images = get_available_images()
    
    # Generate image HTML
    image_html = ""
    for img_index in available_images:
        image_html += f"""
            <div class="image-item">
                <img src="/data/snapshot/expo/{img_index}.jpg?v=1" alt="Expo Image {img_index}" onerror="this.style.display='none'">
                <div class="image-title">Image {img_index}</div>
            </div>
        """
    
    # If no images, show prompt message
    if not available_images:
        image_html = """
            <div class="image-item" style="grid-column: 1 / -1; text-align: center; padding: 40px;">
                <div style="font-size: 18px; color: #666;">No images available</div>
                <div style="font-size: 14px; color: #999; margin-top: 10px;">Waiting for photos...</div>
            </div>
        """
    
    html_content = f"""\
HTTP/1.0 200 OK\r\n\
Content-Type: text/html; charset=utf-8\r\n\
\r\n\
<!DOCTYPE html>
<html>
    <head>
        <meta charset="utf-8">
        <title>Image Gallery</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
                background-color: #f0f0f0;
            }}
            h1 {{
                color: #333;
                text-align: center;
                margin-bottom: 30px;
            }}
            .image-gallery {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 20px;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
            }}
            .image-item {{
                background: white;
                border-radius: 10px;
                padding: 15px;
                box-shadow: 0 4px 8px rgba(0,0,0,0.1);
                text-align: center;
            }}
            .image-item img {{
                max-width: 100%;
                height: auto;
                border-radius: 8px;
                margin-bottom: 10px;
            }}
            .image-title {{
                font-weight: bold;
                color: #333;
                margin-top: 10px;
            }}
            .gallery-title {{
                text-align: center;
                color: #555;
                margin-bottom: 30px;
                font-size: 18px;
            }}
        </style>
    </head>
    <body>
        <h1>Expo</h1>
        <div class="gallery-title">Expo Image Gallery ({len(available_images)} images)</div>
        <div class="image-gallery">
            {image_html}
        </div>
    </body>
</html>
"""
    return html_content.encode('utf-8')

# Function to connect to WiFi
def Connect_WIFI(SSID,KEY):
    # Create WLAN object
    sta = network.WLAN(0)
    # Connect to specified WiFi
    sta.connect(SSID,KEY)
    print(sta.status())
    # Wait until IP address is obtained
    while sta.ifconfig()[0] == '0.0.0.0':
        os.exitpoint()
    # Print network configuration
    print(sta.ifconfig())
    # Return IP address
    ip = sta.ifconfig()[0]
    return ip

# Function to get available image list
def get_available_images():
    """Get available image list from expo folder"""
    images = []
    index = 1
    while True:
        test_path = "data/snapshot/expo/" + str(index) + ".jpg"
        try:
            os.stat(test_path)
            images.append(index)
            index += 1
        except OSError:
            # File doesn't exist, stop searching
            break
    return images

# Function to serve image files
def serve_image(client_stream, path):
    try:
        file_path = path[1:]
        
        # Determine Content-Type
        if path.endswith('.jpg') or path.endswith('.jpeg'):
            content_type = 'image/jpeg'
        elif path.endswith('.png'):
            content_type = 'image/png'
        else:
            content_type = 'application/octet-stream'
        
        # Read image file
        with open(file_path, 'rb') as f:
            image_data = f.read()
        
        # Send HTTP response headers
        response_headers = f"HTTP/1.0 200 OK\r\nContent-Type: {content_type}\r\nContent-Length: {len(image_data)}\r\n\r\n"
        client_stream.write(response_headers.encode('utf-8'))
        
        # Send image data
        client_stream.write(image_data)
        print(f"Served image: {file_path}")
        
    except Exception as e:
        print(f"Error serving image {path}: {e}")
        # Send 404 error
        error_response = b"HTTP/1.0 404 Not Found\r\nContent-Type: text/plain\r\n\r\nImage not found"
        client_stream.write(error_response)

# Main function
def main(micropython_optimize=True):
    # Connect to WiFi and get IP
    ip = Connect_WIFI("Magic6 Pro", "qwertyuiop")
    
    # Create socket object
    s = socket.socket()
    # Get address information
    ai = socket.getaddrinfo("0.0.0.0", 8081)
    addr = ai[0][-1]
    # Set socket options
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    # Bind address
    s.bind(addr)
    # Start listening
    s.listen(5)
    print("Listening, connect your browser to http://%s:8081/" % (ip))

    counter = 0
    # Main loop to handle client connections
    while True:
        # Accept client connection
        res = s.accept()
        client_sock = res[0]
        client_addr = res[1]
        print("Client address:", client_addr)
        # Set non-blocking mode
        client_sock.setblocking(False)
        # Get client stream
        client_stream = client_sock if micropython_optimize else client_sock.makefile("rwb")

        # Read HTTP request headers
        request_data = b""
        while True:
            h = client_stream.read()
            if h is None or h==b'':
                continue
            request_data += h
            print(h)
            if h.endswith(b'\r\n\r\n'):
                break
            os.exitpoint()

        # Parse request path
        try:
            request_lines = request_data.decode('utf-8').split('\r\n')
            first_line = request_lines[0]
            if first_line.startswith('GET '):
                path = first_line.split(' ')[1]
                print("Requested path:", path)
                
                # Check if it's an image request
                if path.startswith('/data/snapshot/expo/') and (path.endswith('.jpg') or path.endswith('.jpeg') or path.endswith('.png') or path.endswith('.jpg?v=1') or path.endswith('.jpeg?v=1') or path.endswith('.png?v=1')):
                    # Handle image request
                    # Remove query parameters
                    clean_path = path.split('?')[0]
                    serve_image(client_stream, clean_path)
                else:
                    # Send HTML page
                    client_stream.write(generate_html_content())
            else:
                # Send HTML page
                client_stream.write(generate_html_content())
        except Exception as e:
            print("Error parsing request:", e)
            # Send HTML page
            client_stream.write(generate_html_content())
        
        # Close client connection
        client_stream.close()

# Run main function
if __name__ == "__main__":
    main()