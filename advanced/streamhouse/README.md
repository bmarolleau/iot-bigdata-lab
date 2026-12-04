# Optional reading: from this lab to a streamhouse architecture

This document is **optional further reading** and is not part of the core IoT lab. It explores how the components built in the lab compare to large-scale, enterprise event-streaming architectures known as **streamhouses**.

---

## 1. Overview: batch vs. in-stream processing

In the main lab, your pipeline stores events first (in InfluxDB or CouchDB) and queries or analyzes them afterwards. Section 9 introduced time-series forecasting using a model in a batch manner on historical data.

Modern event-driven architectures take this a step further: running analytical models and rules **inside the data stream** as events arrive in real time.

### Why it matters

The Confluent course [Building a Streamhouse](https://developer.confluent.io/courses/streamhouse/intro/) highlights a fundamental shift in who consumes data: increasingly, downstream consumers are automated software systems that react to events with *no human in the loop to notice stale data*.

A **streamhouse** keeps the current state of the business continuously updated and governed alongside traditional data warehouses or data lakehouses (without replacing them). Similarly, for AI and machine learning in industrial IoT: a model might be equally accurate whether run immediately or an hour later, but in manufacturing, *"drift has to be caught before it becomes downtime."* ([Managed Model Inference Brings AI into Real-Time Data Streams](https://www.confluent.io/blog/managed-model-inference/)).

---

## 2. How this lab maps to a streamhouse architecture

The table below illustrates how the concepts in this lab correspond to enterprise streaming technologies (such as Apache Kafka and Apache Flink):

| In this lab | In a streamhouse (Confluent / Apache Kafka + Flink) |
|---|---|
| **MQTT topic** | **Kafka topic**: a durable, ordered, distributed log of events that can be replayed |
| **Node-RED Function nodes & 40 °C rule** (Section 6) | **Stream processing with Flink SQL** or Kafka Streams |
| **Validation logic** (Section 8.1) | **Schema Registry**, access control, and data lineage applied to the stream itself |
| **InfluxDB, CouchDB, dashboards** | **Current-state materialized tables** read by applications, analytics, and autonomous agents |
| **Threshold rules / notebook forecast** (Section 9) | **In-stream model inference** evaluated on each incoming event |

---

## 3. MQTT vs. Apache Kafka: choosing the right tool

MQTT and Kafka solve different problems, and industrial architectures commonly use both together.

| Feature | MQTT | Apache Kafka |
|---|---|---|
| **Main role** | Lightweight pub/sub protocol to **collect data from devices** | Distributed, durable **event log** to share and process data across backend systems |
| **Typical clients** | Sensors, gateways, microcontrollers, mobile apps | Backend microservices, stream processors, databases, analytics platforms |
| **Footprint** | Minimal. Runs on constrained hardware and unreliable networks. | Heavier. Runs as a distributed cluster designed for servers and cloud infrastructure. |
| **Delivery guarantees** | QoS 0, 1, or 2 per message | Messages are appended to a log and acknowledged; consumers track their own offset. |
| **History & replay** | Not its purpose. Broker delivers to active subscribers (plus optional retained message per topic). | Core capability. Events are retained for a configured duration and can be **replayed** by new or restarted consumers. |
| **Scalability** | Millions of concurrent device connections with small messages | High-throughput data pipelines partitioned across clusters |
| **Processing** | None built into protocol (handled by Node-RED, edge gateways, or custom code) | Native stream processing engines (Apache Flink, Kafka Streams, ksqlDB) |

### When to use which

- **Use MQTT** at the edge: connecting constrained devices, sensors, or battery-powered hardware over cellular or unstable connections. (This is what our lab does).
- **Use Kafka** in the backend: when multiple teams or enterprise systems need access to the same event streams, when historical event replay is required (e.g., retraining models or reprocessing after bug fixes), or for continuous stream processing at scale.
- **Use Both (the standard IIoT pattern)**: Edge devices publish telemetry over MQTT to a gateway or broker, and an MQTT-Kafka bridge forwards the events into Kafka for enterprise stream processing, storage, and model inference.

---

## Further resources

- [Building a Streamhouse (Confluent Developer Course)](https://developer.confluent.io/courses/streamhouse/intro/)
- [Managed Model Inference Brings AI into Real-Time Data Streams (Confluent Blog)](https://www.confluent.io/blog/managed-model-inference/)
- [Apache Kafka Documentation](https://kafka.apache.org/documentation/)
- [Apache Flink Documentation](https://flink.apache.org/)
