# IoT Lab with Node-RED

Welcome to this practical lab in the **Big Data and IoT** module. You will build an end-to-end IoT data pipeline: simulated sensors publish measurements through MQTT, Node-RED processes the incoming events, databases store the data, and dashboards visualize it. An optional last section introduces time-series forecasting with IBM Granite.

The lab uses an industrial equipment-monitoring scenario. Imagine that you are monitoring a machine in a factory and want to detect abnormal operating conditions before they lead to a failure.

![alt text](images/image-iiot.png)
> **Note:** this lab was reviewed and reworked with [IBM Bob](https://bob.ibm.com/), IBM's AI software development partner. 

## 1. Scenario, objectives and architecture

### Scenario

You are an IoT engineer building a prototype to monitor an industrial machine. The virtual machine exposes three measurements:

- `temp`: machine temperature, in °C
- `humidity`: ambient humidity, in %
- `objectTemp`: surface/object temperature, in °C

The prototype will:

1. Generate simulated sensor measurements with Node-RED.
2. Publish and subscribe to the measurements using MQTT.
3. Process incoming events and apply condition-based rules.
4. Store measurements in InfluxDB, a time-series database.
5. Store enriched events and alerts in CouchDB, a document-oriented NoSQL database.
6. Display live measurements in a Node-RED dashboard and historical data in Grafana.
7. Optionally, discover time-series forecasting with IBM Granite Time Series (TTM).

What you must deliver at the end is described in *Final deliverable* below.

### Learning objectives

By the end of the lab, you should be able to:

- Explain the MQTT publish/subscribe model, topics and Quality of Service (QoS).
- Build a simple event-driven flow in Node-RED.
- Explain the difference between document-oriented storage and time-series storage.
- Select an appropriate database for measurements versus enriched events.
- Apply simple data validation and threshold-based alerting.
- Build a real-time dashboard and query historical time-series data.


### Final deliverable: your IoT prototype

By the end of the lab, the steps above should form one small end-to-end application. Your prototype must:

1. Simulate an industrial machine with at least three measurements and publish them through MQTT (Section 3).
2. Subscribe to the telemetry in Node-RED, then process the incoming messages. Basic validation of the data is a recommended extra (Section 8.1).
3. Store time-series measurements in InfluxDB (Section 5).
4. Implement at least one condition-based rule and store the resulting alert documents in CouchDB (Sections 4 and 6).
5. Display the live data in a Node-RED dashboard (Section 6).

Optional extensions:

- A Grafana dashboard, or a short explanation of how you would use one for historical analysis (Section 7).
- An introduction to time-series forecasting with IBM Granite TTM, using IBM's workshop (Section 9).

**What to submit:**

- A screenshot of the live dashboard, and a screenshot or example query showing your data in InfluxDB.
- Your exported Node-RED flow (`.json`). Remove any password, API key or token before submitting.
- If you did the forecasting extension: your answers to the questions of Section 9.5.

### Architecture

```mermaid
flowchart TB
    S["Virtual industrial machine<br/>Temperature · Humidity · Object temperature"]
    M["MQTT broker<br/>Publish / Subscribe"]
    N["Node-RED<br/>Ingestion · Validation · Enrichment · Rules"]
    I[("InfluxDB<br/>Time-series measurements")]
    C[("CouchDB<br/>Enriched events and alerts")]
    D["Node-RED Dashboard<br/>Live monitoring and interaction"]
    G["Grafana<br/>Historical analysis"]
    T["Historical dataset"]
    F["Granite TTM (optional)<br/>Time-series forecasting"]

    S -->|Telemetry| M
    M -->|Subscribe| N
    N -->|Measurements| I
    N -->|Events and alerts| C
    N --> D
    I --> G
    I --> T
    T --> F
```

### Why use two databases?

The lab deliberately uses **polyglot persistence**: different storage systems for different data needs.

| Requirement | InfluxDB | CouchDB |
|---|---|---|
| Data model | Time-series measurements | JSON documents |
| Typical content | Temperature, humidity, timestamp, sensor tags | Complete event, machine metadata, alert status and context |
| Typical questions | How did temperature evolve? What was the five-minute average? | Which alerts were generated? What information belongs to this event? |
| Main strength in this lab | Time-based queries and aggregations | Flexible document storage and retrieval |

You will store the sensor measurements in InfluxDB and enriched events/alerts in CouchDB. The same incoming MQTT message can be routed to both databases, but it should be shaped appropriately for each one.

### Estimated duration and priority

| Section | Activity | Suggested time | Priority |
|---|---|---:|---|
| 2 | Start the environment and Node-RED | 15 min | Mandatory |
| 3 | Virtual sensor and MQTT | 15 min | Mandatory |
| 4 | CouchDB event storage | 15 min | Mandatory |
| 5 | InfluxDB time-series storage | 15 min | Mandatory |
| 6 | Threshold rules and Node-RED dashboard | 15 min | Mandatory |
| 7 | Grafana | 15 min | Extension (recommended) |
| 8 | Data quality and scale exercises | 20 min | Extension |
| 9 | Introduction to forecasting with Granite TTM | 15–20 minutes for this section, plus the time required to complete IBM's workshop | Optional |

The times are estimates and depend on your computer, network and prior experience.

### Prerequisites

- Basic familiarity with JSON and JavaScript.
- Basic command-line skills.
- Basic understanding of IP addresses, ports and client/server communication.
- Docker Compose or Podman Compose recommended.
- A modern web browser.

## 2. Start the environment and Node-RED

[Node-RED](https://nodered.org/) is a flow-based programming tool. It provides a browser-based editor in which you connect nodes to build event-driven applications. The Node-RED runtime is based on Node.js.

### Recommended: use the supplied Compose environment

Using a single Compose project is the easiest way to run the local components with a consistent network configuration.

Choose one container platform:

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) or [Docker Engine](https://docs.docker.com/engine/install/)
- [Podman Desktop](https://podman-desktop.io/) or [Podman](https://podman.io/docs/installation), with `podman-compose` if needed

Clone the lab repository and start the services:

```bash
git clone https://github.com/bmarolleau/iot-bigdata-lab
cd iot-bigdata-lab
docker compose up -d
```

If your installation uses the standalone `docker-compose` command, use:

```bash
docker-compose up -d
```

For Podman Compose, use the equivalent `podman-compose up -d` command.

The supplied Compose configuration starts the lab services and configures the InfluxDB organization `bigdata-org`, bucket `iot` and lab token `iot-lab-token`. It also builds a Node-RED image with the additional nodes used in the lab.

Open the interfaces:

| Service | Local URL |
|---|---|
| Node-RED | http://localhost:1880 |
| CouchDB Fauxton | http://localhost:5984/_utils |
| InfluxDB | http://localhost:8086 |
| Grafana | http://localhost:3000 |

Inside the Compose network, containers can reach each other using service names, for example `http://couchdb:5984` and `http://influxdb:8086`. **Do not use these service names from your host browser**; use `localhost` and the published port instead.

The Compose configuration uses lab credentials and tokens. They are for this exercise only. Never reuse them in a real deployment.

Notes:

- The Node-RED image is built from `Dockerfile.nodered` and includes `@flowfuse/node-red-dashboard`, `node-red-contrib-influxdb`, `node-red-contrib-cloudantplus` and `node-red-node-random`.
- The `.env.example` file documents the environment variables. Copy it to `.env` if you need to customize the local configuration.
- Data is kept in named volumes.
- `docker compose down` stops and removes the containers but normally preserves named volumes.
- `docker compose down -v` also deletes the volumes and **permanently removes the lab data**.
- The CouchDB database `iotdb` must be created manually in Fauxton unless your supplied Compose setup has been extended to create it.

Useful commands:

```bash
# List services and their status
docker compose ps

# Follow logs from all services
docker compose logs -f

# Follow logs from one service
docker compose logs -f nodered

# Stop the environment
docker compose down
```

If a service does not start, check its logs and verify that the required ports are not already in use.

### Alternative: run Node-RED alone

If you are not using the supplied Compose environment, you can start Node-RED in a container:

```bash
docker run -it -p 1880:1880 \
  -v node_red_data:/data \
  --name mynodered \
  nodered/node-red
```

Then open http://localhost:1880.

Alternatively, install Node.js LTS from [nodejs.org](https://nodejs.org/en/download/) and install Node-RED:

```bash
node -v
npm -v
npm install -g node-red
node-red
```

### Cloud alternative

You may use [FlowFuse](https://flowfuse.com/) to create a hosted Node-RED instance. Cloud deployments are optional and are not the recommended path for this lab, because the databases and networking must also be configured and reachable from the hosted instance.

![FlowFuse Node-RED instance](./images/image.png)

## 3. Create a virtual sensor and communicate with MQTT

### 3.1 Create a virtual sensor

1. Open the Node-RED editor.
2. Drag an **Inject** node, a **Function** node and a **Debug** node onto the workspace.
3. Connect them in this order: Inject → Function → Debug.

   ![Inject, function and debug nodes](./images/image-1.png)
4. Configure the Inject node to repeat every five seconds. Keep the button enabled so that you can also trigger a message manually.

   <img src="./images/image-2.png" alt="inject interval" width="300"/>
5. Configure the Function node with the following code:

   <img src="./images/image-3.png" alt="function" width="400"/>

   *The screenshot shows an older payload structure (`msg.payload.d.*`) and topic. Use the code below: it is the schema used by all the supplied flows.*

```javascript
msg.payload = {
    deviceId: "machine-01",
    timestamp: new Date().toISOString(),
    temp: 28,
    humidity: 79,
    objectTemp: 24
};

return msg;
```

6. Deploy the flow and inspect the Debug panel.

The timestamp and device identifier are included from the beginning so that you can distinguish devices and reason about event time. The three sensor values are initially fixed; you will randomize them later.

### 3.2 Publish measurements using MQTT

MQTT is a lightweight messaging protocol based on a **publish/subscribe** model. A publisher sends a message to a topic on a broker. Subscribers receive messages for topics to which they have subscribed. Publishers and subscribers do not need to know each other directly.

Add an **MQTT Out** node and connect it to the Function node.

For this lab, use the following topic convention:

```text
iot/YOURNAME/telemetry
```

Replace `YOURNAME` with a short unique identifier. Use the same topic in the subscriber flow.

![MQTT out node configuration](./images/image-4.png)

Configure the broker:

- Server: `test.mosquitto.org`
- Port: `1883`
- Connection: unencrypted MQTT for this introductory exercise

> **Public broker warning:** `test.mosquitto.org` is a public educational broker. Other users may publish to or subscribe to topics. Use a unique topic and never publish personal, confidential or sensitive information. This is not a production configuration. 

> **If using MQTT over Websocket :** with `test.mosquitto.org` , user Server:  `ws://test.mosquitto.org:8080/mqtt`

Deploy the flow. Check the Debug panel and verify that messages are published every five seconds.

![Debug panel showing published messages](./images/image-5.png)

### 3.3 Subscribe to the measurements

1. Import [`flow1.json`](./flow1.json) into Node-RED: menu → Import → select or paste the flow JSON.

   ![Import flow](./images/image-6.png)
2. Place the imported nodes on the workspace.
3. Open the MQTT In node.
4. Configure it to use the same broker and topic:

```text
iot/YOURNAME/telemetry
```

![MQTT in node settings](./images/image-7.png)

5. Connect the MQTT In node to a Debug node if the imported flow does not already do so.
6. Deploy the flow.
7. Change a sensor value in the publisher and verify that the subscriber receives the new value.

   ![Subscriber debug output](./images/image-8.png)

The imported flow also contains a `temp` function and a `temp thresh` switch that classify each temperature as safe or critical. You will examine and extend this rule in Section 6.1.

You have now created a simple MQTT publisher/subscriber application.

### 3.4 MQTT questions

Answer these questions in your lab notes:

1. What is the role of the MQTT broker?
2. Can several subscribers receive messages published to the same topic?
3. What is the difference between a publisher and a subscriber?
4. What happens if a subscriber is disconnected when a message is published? Does the answer depend on the QoS and session configuration?
5. What is the purpose of an MQTT topic?
6. What is the difference between QoS 0 and QoS 1? What trade-off does each make?

### Additional exercise: random sensor values

Generate a random temperature between 20 and 35 °C. You can use the provided [`simulator_flow1.json`](./simulator_flow1.json), or modify the Function node yourself.

For example, replace the fixed temperature with:

```javascript
const temp = 20 + Math.random() * 15;
```

Extend the simulator so that humidity and object temperature also vary within plausible ranges. Keep the timestamp and device identifier in every message.

## 4. Store enriched events in CouchDB

### 4.1 Why CouchDB?

[CouchDB](https://couchdb.apache.org/) is a document-oriented NoSQL database. It stores records as JSON documents and is suitable for flexible, semi-structured information.

In this lab, CouchDB will store **enriched events and alerts**, rather than being the primary store for high-frequency time-series measurements.

An example event document could look like this:

```json
{
  "type": "temperature_alert",
  "deviceId": "machine-01",
  "location": "factory-zone-a",
  "timestamp": "2026-12-01T10:00:00.000Z",
  "measurements": {
    "temp": 42.5,
    "humidity": 79,
    "objectTemp": 31
  },
  "threshold": 40,
  "severity": "warning",
  "status": "open"
}
```

The additional fields provide context that is useful when investigating an alert.

### 4.2 Install and configure CouchDB

If you are using the supplied Compose environment, open Fauxton:

http://localhost:5984/_utils

Create a database named:

```text
iotdb
```

If you are running CouchDB separately, start a local container:

```bash
docker run -d \
  -p 5984:5984 \
  -e COUCHDB_USER=admin \
  -e COUCHDB_PASSWORD=password \
  --name couchdb \
  couchdb:3
```

Open http://localhost:5984/_utils and log in using the credentials configured above. These credentials are for local teaching use only.

### Cloud alternative: IBM Cloudant (instead of local CouchDB)

If you cannot run CouchDB locally, you can use **IBM Cloudant**, IBM's managed document database with a CouchDB-compatible API. This is an alternative deployment: the recommended/default lab setup remains the local Docker/Podman Compose environment described in Section 2. You do not need Cloudant if you are using the local CouchDB container.

The original lab route uses IBM SkillsBuild academic access and an IBM Cloud Feature Code. Eligibility and the available plans depend on your institution and IBM's current offer; follow the current IBM instructions if a step or screen has changed.

#### A. Obtain academic access and create an IBM Cloud account

1. **Register with IBM SkillsBuild Technology Access.** Students and academic staff should use an institution-issued academic email address where possible. Follow the [IBM SkillsBuild / Academic Initiative registration instructions](https://github.com/academic-initiative/documentation/blob/main/academic-initiative/how-to/How-to-register-with-the-IBM-Academic-Initiative/readme.md). The entry point is [IBM Academic](https://ibm.com/academic).
2. **Create an IBM Cloud account.** Follow the [IBM Cloud account creation instructions](https://github.com/academic-initiative/documentation/blob/main/academic-initiative/how-to/How-to-create-an-IBM-Cloud-account/readme.md). If the academic offer requires a Feature Code, use the registration option for a code during account creation.
3. **Request an IBM Cloud Feature Code** through [IBM SkillsBuild Technology Access](https://github.com/academic-initiative/documentation/blob/main/academic-initiative/how-to/How-to-request-and-IBM-Cloud-Feature-Code/readme.md). The code may be displayed in the portal and/or sent by email, depending on the current process.
4. **Apply the Feature Code** to your IBM Cloud account using the [Feature Code application instructions](https://github.com/academic-initiative/documentation/tree/main/academic-initiative/how-to/How-to-apply-an-IBM-Cloud-Feature-Code).

> **Billing caution:** Read the account and plan details carefully. Do not add a payment card or switch to a paid account unless you understand and intend to accept the billing terms. Academic access and promotional codes are subject to IBM eligibility and conditions.

#### B. Create a Cloudant service instance

1. Sign in to the [IBM Cloud console](https://cloud.ibm.com/).
2. Open the **Catalog**, search for **Cloudant**, and select the Cloudant service. You can also start from the [Cloudant catalog page](https://cloud.ibm.com/catalog/services/cloudant).

   ![Cloudant in the IBM Cloud catalog](./images/image-18.png)
3. Select the region, resource group, service name and authentication option requested by the current creation form. Use the defaults where appropriate for the lab.
4. Select the **Lite (Free)** plan if it is offered to your account and is suitable for the exercise. Plan names, eligibility, quotas and availability can change; check the current catalog and pricing before creating the instance.
5. Click **Create** and wait until the service instance is active.
6. Open the instance from **Resource List**. Go to **Service credentials** and choose **New credential**. Create a credential with a role appropriate for this lab.

   ![Resource List](./images/image-19.png)

   ![New credential](./images/image-20.png)
7. Record the generated service credential's **`url`** and **`apikey`**. Keep them private. The `url` is an HTTPS endpoint. Depending on the authentication option selected for the instance, credentials may also include legacy `username` and `password` fields. Only use those fields if legacy authentication is enabled and your Node-RED node is configured for it.

   ![Service credentials](./images/image-21.png)

For current IBM instructions, see [Getting started with Cloudant](https://cloud.ibm.com/docs/Cloudant?topic=Cloudant-getting-started-with-cloudant) and [locating service credentials](https://cloud.ibm.com/docs/cloudant-gen2?topic=cloudant-gen2-locating-your-service-credentials). Do not publish API keys, passwords, or credential screenshots in your repository or lab report.

#### C. Prepare the database

Open the Cloudant service dashboard and create a database named `iotdb` if it does not already exist. This is the database name used in the Node-RED flow below.

### 4.3 Connect Node-RED to CouchDB / Cloudant

The supplied Compose-based Node-RED image already includes `node-red-contrib-cloudantplus`. If you are running Node-RED without the supplied image, install the node package manually:

1. Open the Node-RED menu (top-right).
2. Select **Manage palette**.
3. Search for `node-red-contrib-cloudantplus` and install it.

   ![Install node-red-contrib-cloudantplus](./images/image-22.png)
4. In the **Storage** category, add a **Cloudant OUT** node. Connect it to the Function node that prepares the JSON document.

   ![Cloudant out node](./images/image-23.png)

   ![Cloudant out node connected](./images/image-24.png)
5. Double-click the Cloudant OUT node to configure its connection and target database (`iotdb`).

   <img src="./images/image-26.png" alt="cloudant out" width="400"/>

Choose the connection settings that match your deployment:

- **IBM Cloudant:** Use the HTTPS service URL from the Cloudant service credentials. Configure authentication using the method supported by the installed `node-red-contrib-cloudantplus` version. If the node requests legacy username/password authentication, the Cloudant instance must have legacy credentials enabled and you must use the generated `username` and `password`. If the node explicitly supports IAM/API-key authentication, use the generated `apikey` in the field documented by that node. Do not assume that an API key can be pasted into a password field.

  <img src="./images/image-25.png" alt="cloudant credentials" width="400"/>
- **Local CouchDB in the supplied Compose network:** use `http://couchdb:5984` as the host and the local CouchDB username/password configured by your Compose environment. The hostname `couchdb` works from another container on the same Compose network.

  <img src="./images/image-41.png" alt="local CouchDB configuration" width="400"/>
- **Local CouchDB in a separate container:** use an address reachable from the Node-RED container. The original lab demonstrates inspecting a Podman container IP with:

  ```bash
  podman inspect --format='{{.NetworkSettings.IPAddress}}' couchdb
  ```

  Then configure the host as `http://<IP>:5984`. Container IP addresses can change, so a shared Compose/Podman network and service/container hostname are preferable when available.

  <img src="./images/image-42.png" alt="CouchDB host" width="400"/>

**Important networking distinction:** `http://couchdb:5984` is for containers sharing the Compose network. From your host browser, use `http://localhost:5984`. For IBM Cloudant, use the HTTPS URL supplied by IBM; do not replace it with a local hostname or an `http://` URL.

After configuring the node, click **Done**, deploy the flow and check the node's status.

<img src="./images/image-27.png" alt="validate configuration" width="400"/>
<img src="./images/image-28.png" alt="node-red deploy" width="300"/>

#### Test document insertion

Trigger the Inject node or wait for the next sensor message. Confirm that the Cloudant OUT node reports a successful connection/write:

![Cloudant out connected](./images/image-29.png)

Then open the Cloudant dashboard (or local CouchDB Fauxton at [http://localhost:5984/_utils](http://localhost:5984/_utils)) and verify that a document has appeared in the `iotdb` database.

![Document in iotdb](./images/image-44.png)

### 4.4 Insert an enriched event

Route a copy of the incoming MQTT message to a Function node, then to the CouchDB/Cloudant output node.

For a simple first test, create a JSON document in the Function node:

```javascript
const data = msg.payload;

msg.payload = {
    type: "sensor_measurement",
    deviceId: data.deviceId || "machine-01",
    timestamp: data.timestamp || new Date().toISOString(),
    location: "factory-zone-a",
    measurements: {
        temp: data.temp,
        humidity: data.humidity,
        objectTemp: data.objectTemp
    }
};

return msg;
```

Configure the output node to write to the `iotdb` database. Node configuration and document-ID behavior can vary by node package; follow the node's configuration panel and check its status after deployment.

Trigger the Inject node or wait for the next MQTT message. Open Fauxton and verify that documents are being created in `iotdb`.

### 4.5 CouchDB questions

1. Why is a JSON document useful for storing an enriched event?
2. What is the difference between a sensor measurement and an alert document?
3. Which fields would you add to help identify the machine, its location and the event severity?
4. How would you retrieve all alert documents for `machine-01`?
5. Why might CouchDB be a better fit for enriched event records than for every high-frequency sensor measurement?

## 5. Store time-series measurements in InfluxDB

### 5.1 Why a time-series database?

A time series is a sequence of measurements associated with timestamps. Examples include industrial sensor readings, server metrics, rainfall and stock prices.

InfluxDB is designed for storing and querying time-series data. In this lab, it will store the numerical sensor measurements over time.

For the InfluxDB 2.x data model used in this lab:

- **Bucket:** named location where time-series data is stored.
- **Measurement:** logical grouping of related points, for example `iot_sensors`.
- **Tags:** metadata that is useful for filtering and grouping, such as `deviceId` or `location`.
- **Fields:** values that change over time, such as temperature and humidity.
- **Timestamp:** time associated with the measurement.

A useful rule of thumb is to use tags for relatively stable identifying metadata and fields for measured values. Avoid putting highly variable or unique values (such as a unique event ID) into tags, because excessive tag cardinality can affect performance.

### 5.2 Install and configure InfluxDB

The supplied Compose environment preconfigures InfluxDB 2.x with:

- Organization: `bigdata-org`
- Bucket: `iot`
- Token: the lab token configured in the environment

Open http://localhost:8086.

If you are not using Compose, start InfluxDB 2.7 locally:

```bash
docker run -d \
  -p 8086:8086 \
  --name influxdb \
  influxdb:2.7
```

Open http://localhost:8086 and complete the initial setup. Create an organization named `bigdata-org`, a bucket named `iot`, and an API token with the permissions required for the lab. Keep the token private.

![InfluxDB setup](./images/image-43.png)

> This exercise uses **InfluxDB 2.x and Flux**. Do not assume that instructions or query examples for other InfluxDB major versions are interchangeable.

### 5.3 Connect Node-RED to InfluxDB

The supplied Compose-based Node-RED image includes `node-red-contrib-influxdb`. Otherwise, install it through **Manage palette**.

![Install node-red-contrib-influxdb](./images/image-45.png)

1. Add an **InfluxDB Out** node.

   ![InfluxDB out node](./images/image-48.png)
2. Configure the connection:
   - Compose hostname: `influxdb`
   - Port: `8086`
   - Organization: `bigdata-org`
   - Bucket/database setting: `iot`, according to the node configuration
   - Token: your lab token
3. Select the appropriate InfluxDB version in the node configuration.

   <img src="./images/image-51.png" alt="influx nodered" width="400"/>

   <img src="./images/image-47.png" alt="influx server" width="400"/>

When Node-RED and InfluxDB run in separate containers, ensure that they share a network. Use `http://influxdb:8086` only when `influxdb` is a resolvable service name on that shared network.

### 5.4 Insert measurements

Connect the MQTT In node to a Function node, then connect the Function node to the InfluxDB Out node.

<img src="./images/image-49.png" alt="insert influx" width="400"/>

The InfluxDB output node used in the supplied flow ([`flows_final.json`](./flows_final.json)) expects a payload containing fields and tags. Use the following example, and check that the measurement name in the node configuration is `iot_sensors`:

```javascript
const data = msg.payload;

const fields = {
    temp: Number(data.temp),
    humidity: Number(data.humidity),
    objectTemp: Number(data.objectTemp)
};

const tags = {
    deviceId: data.deviceId || "machine-01",
    location: "factory-zone-a"
};

msg.payload = [fields, tags];
return msg;
```

The InfluxDB node should write the point using the current timestamp if no timestamp is supplied by the node's configured input format. If you want to preserve the sensor's event timestamp, configure the node to accept it and verify the resulting timestamps in the Data Explorer. Do not silently substitute processing time for event time when analyzing delayed or out-of-order messages.

Deploy the flow and verify that points are being written.

### 5.5 Query the measurements with Flux

Open the InfluxDB Data Explorer and use Script mode. The following query assumes that the measurement is named `iot_sensors` and that the tags are `deviceId` and `location`:

```flux
from(bucket: "iot")
  |> range(start: -1d, stop: now())
  |> filter(fn: (r) => r["_measurement"] == "iot_sensors")
  |> filter(fn: (r) =>
      r["_field"] == "humidity" or
      r["_field"] == "objectTemp" or
      r["_field"] == "temp")
  |> filter(fn: (r) => r["deviceId"] == "machine-01")
  |> filter(fn: (r) => r["location"] == "factory-zone-a")
```

The supplied [`flows_final.json`](./flows_final.json) writes these same tags (`deviceId` and `location`). Make sure that the tags in the query match the tags written by your own Function node.

![Flux query in the Data Explorer](./images/image-50.png)

You can also use an InfluxDB In node in Node-RED to read data back from the database.

![InfluxDB in node](./images/image-52.png)

### 5.6 InfluxDB questions

1. What is the difference between a tag and a field?
2. Why is a timestamp essential for time-series data?
3. How would you calculate the average temperature over five-minute windows?
4. What could happen if you use a unique tag value for every measurement?
5. Why is InfluxDB useful for historical sensor analysis?

## 6. Implement condition-based rules and build a live dashboard

A condition-based rule evaluates incoming measurements and generates an event when a threshold is crossed. You do not need to build one from scratch: the flow you imported in Section 3.3 ([`flow1.json`](./flow1.json)) already contains a temperature rule. This section examines it, tests it, and then extends it so that alerts are stored in CouchDB.

### 6.1 Use and extend the temperature rule

#### The rule already in your flow

The imported flow contains the following nodes:

| Node | Type | Role |
|---|---|---|
| `mqtt in` | MQTT In | Receives the sensor message |
| `temp` | Function | Extracts the temperature and keeps the full reading: `{ payload: msg.payload.temp, topic: 'Temperature', measurements: msg.payload }` |
| `temp thresh` | Switch | Tests `msg.payload`: output 1 if `<= 40`, output 2 if `> 40` |
| `safe` | Template | Output 1: `Temperature(<value>) within safe limits` |
| `danger` | Template | Output 2: `Temperature (<value>) critical` |
| `cpustatus` | Debug | Displays the result of either branch |

```mermaid
flowchart LR
    A[mqtt in] --> B[temp]
    B --> C{temp thresh}
    C -->|"<= 40"| D[safe]
    C -->|"> 40"| E[danger]
    D --> F[cpustatus]
    E --> F
```

> **Message schema:** the supplied flows use the flat payload published in Section 3.1 (`{ deviceId, timestamp, temp, humidity, objectTemp }`) on the topic `iot/YOURNAME/telemetry`. The `temp` function therefore reads `msg.payload.temp` and keeps the whole reading in `msg.measurements`, which the alert document below uses.

Open the `temp thresh` node and check the two rules. The switch uses numeric comparison on `msg.payload`, which is the temperature set by the `temp` function.

#### Test the rule

1. Deploy the flow and open the Debug panel.
2. Publish a message with a temperature of 28, as in Section 3.1. The `cpustatus` node should display `Temperature(28) within safe limits`.
3. Publish a message with a temperature above 40 (for example, change `temp: 28` to `temp: 45` in the publisher). The `cpustatus` node should display `Temperature (45) critical`.

> The simulator in [`simulator_flow1.json`](./simulator_flow1.json) generates temperatures between 20 and 35 °C, so it never exceeds 40 °C. To see `critical` messages from a simulator, use the generator in [`flows_final.json`](./flows_final.json) (0 to 99 °C), or change the range in your own Function node.


#### Store the alerts in CouchDB

At the moment the rule only writes a message to the Debug panel. To keep a record of the alerts, extend the flow:

1. Add a **Function** node named `alert document` and connect it to **output 2** of `temp thresh` (the `> 40` branch). Connect it directly to the switch, not to the `danger` template: the template replaces `msg.payload` with text and the temperature would be lost.
2. Connect `alert document` to the **Cloudant OUT** node that you configured for `iotdb` in Section 4.3, or add a new one.
3. Use the following code in `alert document`. It relies on `msg.payload` (the temperature) and `msg.measurements` set by the `temp` function:

```javascript
const m = msg.measurements || {};

msg.payload = {
    type: "temperature_alert",
    deviceId: m.deviceId || "machine-01",
    timestamp: m.timestamp || new Date().toISOString(),
    location: "factory-zone-a",
    measurements: {
        temp: Number(msg.payload),
        humidity: Number(m.humidity),
        objectTemp: Number(m.objectTemp)
    },
    threshold: 40,
    severity: "warning",
    status: "open"
};

return msg;
```

4. Deploy the flow, publish a temperature above 40, and verify in Fauxton that a document with `"type": "temperature_alert"` appears in `iotdb`. Publish a temperature of 28 and verify that **no** alert document is created.

> This is a simple threshold rule, not a complete predictive-maintenance system. Real systems often need persistence over time, hysteresis, multiple signals and domain-specific validation to avoid excessive or misleading alerts.

### 6.2 Install Node-RED Dashboard

The lab uses **FlowFuse Node-RED Dashboard** (`@flowfuse/node-red-dashboard`), also known as Dashboard 2.0. It is different from the older `node-red-dashboard` package.

The supplied Compose image already includes it. Otherwise:

1. Open the Node-RED menu.
2. Select **Manage palette**.
3. Search for `@flowfuse/node-red-dashboard`.
4. Install it.

   <img src="./images/image-11.png" alt="install node" width="400"/>

The dashboard nodes will appear in the palette, and a Dashboard section will be available in the editor.

<img src="./images/image-12.png" alt="dashboard" width="200"/>

![Dashboard sidebar](./images/image-13.png)

### 6.3 Create the dashboard

1. Import [`flow2.json`](./flow2.json).

   ![Import flow2.json](./images/image-14.png)
2. Place the imported nodes on the workspace.

   ![Imported dashboard nodes](./images/image-15.png)

3. Connect the dashboard nodes to the relevant incoming sensor values:
   - Temperature gauge to `temp`.
   - Humidity display to `humidity`.
   - Object temperature display to `objectTemp`.
   - Chart to the temperature stream.

   ![Connected dashboard nodes](./images/image-16.png)
4. Deploy the flow.
5. Open the Dashboard link from the Dashboard sidebar. In the supplied setup, the URL is typically http://localhost:1880/dashboard.

   ![Open dashboard](./images/image-30.png)

   ![Dashboard](./images/image-31.png)
6. Customize titles, labels, units and layout.

   Example: select the Dark theme in the Dashboard sidebar.

   ![Dashboard theme](./images/image-32.png)

The supplied final flow is available as [`flows_final.json`](./flows_final.json). Before deploying it, replace `YOURNAME` in all MQTT topics (`iot/YOURNAME/telemetry`) with your own identifier and verify the broker configuration. The same applies to `flow1.json` and `simulator_flow1.json`.

![Final flow](./images/image-40.png)

### 6.4 Randomize the measurements

Install `node-red-node-random` if it is not already present. Alternatively, generate random values in a Function node.

![Install node-red-node-random](./images/image-34.png)

For example:

```javascript
msg.payload = {
    deviceId: "machine-01",
    timestamp: new Date().toISOString(),
    temp: 20 + Math.random() * 20,
    humidity: 40 + Math.random() * 40,
    objectTemp: 18 + Math.random() * 20
};

return msg;
```

Deploy the flow and observe the dashboard. If you use the supplied random nodes, configure each range and connect the outputs to the appropriate message fields.

![Random nodes](./images/image-35.png)

![Random nodes configuration and dashboard](./images/image-36.png)

Optional: add a Dashboard button that triggers a measurement manually.

![Dashboard button](./images/image-37.png)

![Button configuration](./images/image-38.png)

![Button connected to the flow](./images/image-39.png)

### 6.5 Questions

1. What is the difference between a live dashboard and a historical analysis dashboard?
2. Why should an alert include context such as device ID, timestamp and location?
3. What are the limitations of a single fixed temperature threshold?
4. How could you prevent an alert from being generated repeatedly when the temperature remains above the threshold?

## 7. Advanced visualization with Grafana (recommended extension)

Grafana is used here for historical analysis and more advanced time-series visualization. Node-RED Dashboard is closer to the live IoT application and can include interactive controls; Grafana is particularly useful for querying and comparing historical measurements.

### 7.1 Start Grafana

The supplied Compose environment already includes Grafana. Open:

http://localhost:3000

If you run Grafana separately, you can start a local container:

```bash
docker run -d -p 3000:3000 --name grafana grafana/grafana
```

If Grafana and InfluxDB are separate containers, make sure they share a Docker network. The hostname `influxdb` works only when it is resolvable from the Grafana container.

### 7.2 Add InfluxDB as a data source

1. In Grafana, add a data source and select **InfluxDB**.

   ![Add Grafana data source](./images/image-57.png)
2. Configure the connection using the InfluxDB 2.x / Flux query option.
3. Set the URL:
   - Compose network: `http://influxdb:8086`
   - Separate local installation: use an address reachable from the Grafana container.
4. Enter the organization `bigdata-org`, the `iot` bucket and the InfluxDB API token.

   Create a new token from the InfluxDB UI if necessary:

   ![InfluxDB API token](./images/image-53.png)
5. Save and test the data source.

   ![Grafana data source](./images/image-55.png)

   ![Grafana data source test](./images/image-54.png)

Do not expose tokens in screenshots or commit them to the repository.

### 7.3 Create a dashboard

Create a new dashboard and add panels using the same Flux query as in the InfluxDB Data Explorer. Include at least:

- Temperature over time.
- Humidity over time.
- Object temperature over time.
- A useful aggregation, such as average temperature over a selected time interval.

Save the dashboard.

![Grafana dashboard](./images/image-56.png)

### 7.4 Compare the dashboards

In your lab notes, explain:

- Which dashboard is better suited to live monitoring and interaction?
- Which is better suited to historical exploration?
- What additional information can be obtained by aggregating measurements over time?

## 8. Data quality and scalability exercises (extension)

These exercises connect the implementation to common Big Data and IoT challenges.

### 8.1 Data quality (about 15 minutes)

Real sensors send bad data. Make your simulator occasionally produce faulty messages, then block them before they reach the databases.

1. In the simulator Function node, add faults, for example:

   ```javascript
   const r = Math.random();
   if (r < 0.1) delete msg.payload.temp;        // missing value
   else if (r < 0.2) msg.payload.temp = -999;   // invalid value
   else if (r < 0.3) msg.payload.temp = 5000;   // implausible value
   ```

2. After the `mqtt in` node, add a Function node with two outputs:

   ```javascript
   const t = msg.payload.temp;
   if (typeof t !== "number" || t < -20 || t > 80) return [null, msg]; // output 2: rejected
   return [msg, null];                                                  // output 1: valid
   ```

3. Connect output 1 to the InfluxDB and CouchDB branches, and output 2 to a Debug node (or a separate CouchDB database) so rejected messages can still be inspected.

**Check:** after two minutes, InfluxDB contains no temperature outside -20 to 80 °C.

*Optional:* also generate a duplicate message and a message with an older timestamp, and detect them (this needs `context` storage of the last message).

Questions:

1. Which validation rules did you implement?
2. Should invalid data be discarded or kept for troubleshooting? Why?
3. What is the difference between event time (when the sensor measured) and processing time (when Node-RED handled the message)? Why do out-of-order timestamps matter?

### 8.2 Estimate data volume (about 15 minutes)

`messages per day = sensors × 86,400 ÷ interval in seconds`

Assume an average message size of **200 bytes**. Fill in the cells marked `?`, then multiply the storage by 2 to 3 to account for indexes, tags, replication and metadata.

| Scenario | Messages per day | Raw storage per day |
|---|---|---|
| 1 sensor, one message every 5 s | 17,280 | about 3.5 MB |
| 100 sensors, one message every 1 s | 8,640,000 | ? |
| 10,000 sensors, one message every 1 s | ? | ? |

Question: which component would break first at 10,000 sensors, and why? Consider the MQTT broker, network bandwidth, Node-RED, database writes, tag cardinality and dashboard queries.

### 8.3 Streaming versus batch processing

Classify each task as primarily streaming or batch-oriented:

| Task | Processing style |
|---|---|
| Detect a temperature threshold as a message arrives | Streaming |
| Generate an alert immediately | ? |
| Calculate the average temperature for yesterday | Batch / historical query |
| Compare weekly temperature trends | ? |
| Forecast future temperature from a prepared historical dataset | Model inference on a time-series window |

Explain why a complete IoT data platform often needs both continuous processing and historical analysis.

## 9. Introduction to time-series forecasting with IBM Granite (optional)

This section (15–20 minutes for this section, plus the time required to complete IBM's workshop) shows how the data produced by your IoT pipeline could feed a **time-series model**. The hands-on part is IBM's own introductory workshop. You do not have to build a forecasting workflow yourself.

![alt text](images/TTS.png)

### 9.1 From IoT monitoring to forecasting

In the previous sections, you built an IoT pipeline to monitor an industrial machine:

- Node-RED generates and processes sensor measurements.
- MQTT transports the measurements.
- InfluxDB stores the historical temperature readings.
- Node-RED and Grafana display the measurements.

So far, you have mainly monitored the machine's **current and past behavior**. But imagine that you could also answer this question:

**What will the machine's temperature be in the next few minutes?**

This is the purpose of *time-series forecasting*: using historical measurements to estimate future values. For example:

| IoT monitoring | Time-series forecasting |
|---|---|
| Current temperature is 42 °C | Temperature is expected to reach 45 °C |
| Temperature exceeded 40 °C | Temperature is expected to keep increasing |
| Generate an alert after crossing a threshold | Potentially warn an operator before the threshold is reached |

Forecasting can therefore complement the threshold-based rules you implemented in Section 6. Note that forecasting is not the same as anomaly detection: forecasting predicts future values, while anomaly detection identifies observations that differ from expected behavior.

### 9.2 What is IBM Granite Time Series?

[IBM Granite Time Series](https://www.ibm.com/granite) includes pre-trained models designed to analyze numerical time-series data. One of them is **Granite TTM (TinyTimeMixer)**.

Unlike a traditional language model (LLM), TTM does not generate text. It takes historical numerical measurements as input and predicts future values. It belongs to the family of *time-series foundation models*: a pre-trained model can forecast without having to be trained from scratch for every machine, and TTM is small enough to run on a laptop CPU.

### 9.3 How does this connect to our IoT architecture?

```mermaid
flowchart TB
    A["Virtual machine"] --> B["MQTT"]
    B --> C["Node-RED"]
    C --> D[("InfluxDB")]
    D -->|"Historical sensor measurements"| E["Time-series dataset"]
    E --> F["IBM Granite TTM"]
    F --> G["Future temperature forecast"]
```

Node-RED and InfluxDB are responsible for collecting and storing the data. Granite TTM is an additional analysis component that can use this historical data to make predictions.

The important idea is that **the same type of sensor data you have collected can be used by a forecasting model**.

### 9.4 Hands-on exercise: discover Granite TTM

Now that you understand the connection between IoT data and time-series forecasting, explore IBM's introductory workshop:

[**IBM Granite Time Series Workshop – Lab 1: Energy Demand Forecasting – Basic Inference**](https://ibm-granite-community.github.io/granite-timeseries-workshop/lab-1/)

This exercise introduces the basic use of a pre-trained Granite TTM model through a Jupyter notebook. Follow the workshop's instructions:

1. Open the Lab 1 page.
2. Follow the [workshop pre-work](https://ibm-granite-community.github.io/granite-timeseries-workshop/pre-work/) to prepare the environment, either locally (Python 3.11 or 3.12) or remotely on Google Colab, which needs a Google account.
3. Open and run the notebook described in Lab 1.
4. Observe the historical energy-demand data and the forecast generated by Granite TTM.
5. Identify the historical measurements provided to the model and the future values it predicts.

> **This is a separate exercise, not a continuation of your lab.** IBM's Lab 1 uses an hourly **electricity-demand dataset from Spain**, downloaded by the notebook itself. It does not read the data stored in your InfluxDB. The objective here is to understand how forecasting works, not to rebuild the IoT pipeline.

The installation and the model download need an internet connection. Model names, library versions and hardware requirements evolve: follow the workshop's current instructions.

### 9.5 Connect the workshop to our industrial IoT scenario

After completing the IBM exercise, answer these questions in your lab notes:

1. What is the difference between monitoring a sensor's current temperature and forecasting its future temperature?
2. What historical information does a time-series model need to make a prediction?
3. What steps would be needed to adapt our InfluxDB temperature measurements for use with a time-series forecasting model such as Granite TTM?
   - **Regularize time intervals:** Aggregate raw InfluxDB points into a strictly uniform time grid (e.g., using `aggregateWindow(every: 1s, fn: mean)` in Flux) to eliminate network jitter.
   - **Pivot and reshape:** Transform InfluxDB's tall key-value schema into a tabular format (a timestamp column and a `temp` column).
   - **Handle missing values:** Impute any communication dropouts (e.g., forward-fill or linear interpolation), as models require contiguous numerical inputs.
   - **Supply sufficient context history:** Ensure at least 512 consecutive points are available (the context length required by Granite TTM `512-96` to forecast 96 future points).
   - **Ensure physical dynamics:** Use signals with underlying periodicity or trends rather than pure random noise.
   *(For a complete hands-on guide and notebook, see [`advanced/granite-ttm-on-your-data`](./advanced/granite-ttm-on-your-data/README.md).)*
4. Could a forecast help an engineer detect a potential machine problem before the temperature reaches the 40 °C threshold?
5. Where would you place a forecasting component in the architecture of our IoT application?

A forecast alone does not establish that a machine will fail. Real predictive maintenance requires appropriate signals, domain knowledge, validation and a careful assessment of false alarms and missed failures.

**Takeaway:** MQTT, Node-RED and InfluxDB provide the data pipeline. Granite TTM adds a forecasting capability on top of the historical data. Together, these technologies illustrate how an IoT application can evolve from simple monitoring towards predictive maintenance.

*Optional further reading:* [Lab 2: Preprocessing and Performance Evaluation](https://ibm-granite-community.github.io/granite-timeseries-workshop/lab-2/) of the same workshop.

## 10. Going further: streamhouse and event-driven architectures (optional reading)

In this lab, your pipeline stores events first and queries or analyzes them afterwards (batch processing). In modern industrial architectures, models and stream processors can also run **directly inside the data stream** as events arrive in real time.

If you are interested in exploring how IoT pipelines scale to distributed streaming platforms (such as Apache Kafka and Apache Flink) and how streamhouse architectures unify streaming with data lakes, see:

- [`advanced/streamhouse`](./advanced/streamhouse/README.md): an optional reading note comparing MQTT and Kafka, and mapping this lab's components to a streamhouse architecture.
- Confluent course: [Building a Streamhouse](https://developer.confluent.io/courses/streamhouse/intro/)
- Confluent blog: [Managed Model Inference Brings AI into Real-Time Data Streams](https://www.confluent.io/blog/managed-model-inference/)

## 11. Troubleshooting

| Symptom | Things to check |
|---|---|
| Node-RED editor does not open | Is the container running? Is port `1880` already in use? Check `docker compose ps` and logs. |
| MQTT messages are not received | Check that publisher and subscriber use the same broker, port and exact topic. Check the MQTT node status. |
| MQTT messages from another student appear | The public broker is shared. Use a unique topic containing your identifier. |

When troubleshooting, inspect the Node-RED Debug sidebar and the logs for the relevant container:

```bash
docker compose logs -f nodered
docker compose logs -f influxdb
docker compose logs -f couchdb
docker compose logs -f grafana
```

---

## Appendix: notes for instructors

- The recommended route is the supplied Compose environment. Native and cloud alternatives are useful extensions but increase setup variability.
- The public MQTT broker is suitable only for non-sensitive demonstrations.
- The lab uses InfluxDB 2.x / Flux examples. Pin and test the versions of the containers and Node-RED palette packages.
- Section 9 is a short introduction that sends students to IBM's Granite Time Series Workshop (Lab 1, electricity-demand data). It needs an internet connection and either Python 3.11/3.12 or a Google account for Colab. For a stronger integration exercise using the students' own InfluxDB data, see [`advanced/granite-ttm-on-your-data`](./advanced/granite-ttm-on-your-data/README.md).
