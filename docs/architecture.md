# SAGE System Architecture

## Overview

SAGE is a multi-agent personalized learning system designed to understand
a student's context, identify learning gaps, create a personalized strategy,
retrieve relevant learning content, evaluate performance, and continuously
adapt the learning experience.

## High-Level Architecture

```text
                    STUDENT
                       |
                       v
                +--------------+
                |   PERCEIVE   |
                | Student      |
                | Context      |
                +------+-------+
                       |
                       v
                +--------------+
                |    REASON    |
                | Diagnostic & |
                | Gap Agent    |
                +------+-------+
                       |
                       v
                +--------------+
                |     PLAN     |
                | Curriculum & |
                | Strategy     |
                +------+-------+
                       |
                       v
                +--------------+
                |     ACT      |
                | Content/RAG  |
                +------+-------+
                       |
                       v
                +--------------+
                |   STUDENT    |
                |   LEARNING   |
                +------+-------+
                       |
                       v
                +--------------+
                |   OBSERVE    |
                | Evaluation   |
                +------+-------+
                       |
                       v
                +--------------+
                |    ADAPT     |
                | Feedback &   |
                | Replanning   |
                +------+-------+
                       |
                       +--------------------+
                                            |
                                            v
                                      Updated Plan