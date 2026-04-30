const invokeAgent = async () => {
    const url = "http://localhost:8080/2015-03-31/functions/function/invocations";
    const apiKey = "doeLcSCa1vQ5mojv0ULcOvsh7hgB-xYefNCTmvYbDDmAdPaiLWq";

    // Structure the event exactly how your Python lambda_handler expects it
    const eventPayload = {
        headers: {
            "Authorization": `Bearer ${apiKey}`
        },
        body: JSON.stringify({
            user_prompt: "Generate an email summarizing the content of the PDF. Only include key points and be clear with specifics. Don't need to put greetings or sign-offs.",
            pdf_link: "https://rbidocs.rbi.org.in/rdocs/notification/PDFs/NT1668608B65943A84A6AB149066C619DBF6E.PDF",
            system_prompt: "You are a Risk Department employee."
        })
    };

    try {
        const response = await fetch(url, {
            method: 'POST',
            body: JSON.stringify(eventPayload) // This becomes the 'event' in Python
        });

        const result = await response.json();
        
        // The Lambda returns a JSON string in the 'body' field
        const innerBody = JSON.parse(result.body);
        //console.log("result:", result);
        //console.log("response:", response);
        //console.log("Full Response:", innerBody);
        if (result.statusCode === 200) {
            console.log("Success!", innerBody.email_response);
        } else {
            console.error("Auth Error:", innerBody.error, innerBody.message);
        }
    } catch (error) {
        console.error("Connection Failed:", error);
    }
};

invokeAgent();