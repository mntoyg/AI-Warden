#!/usr/bin/env bash

phase_h_log_probe_result() {
    local rc="$1" output="$2"
    case "$rc" in
        0) return 0 ;;
        1) return 1 ;;
        125)
            case "$output" in
                *"bind source path does not exist"*) return 1 ;;
                *) return 2 ;;
            esac
            ;;
        *) return 2 ;;
    esac
}
