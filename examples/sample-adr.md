# ADR-0099: Provision Shared EKS Cluster for Internal Services

## Context

Multiple product teams need an AWS EKS cluster to run containerized workloads in `us-east-1`.

## Decision

Provision a shared Amazon EKS cluster with private worker nodes and IRSA enabled.
